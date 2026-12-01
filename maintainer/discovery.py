"""Design an offline engineering tool from a real, previously uncovered interface."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
from urllib.error import URLError

from public_sources import FIELD, action_sources, inference_sources


class Unsupported(ValueError):
    """This source cannot produce a sufficiently tested project."""


def project(name, family, contract, url, cases, invalid, purpose, limits):
    response = family == "response_contract"
    suffix = "response-check" if response else "input-preflight"
    title = name.replace("-", " ").title() + (" Response Check" if response else " Action Input Preflight")
    fingerprint = hashlib.sha256(json.dumps([family, contract], sort_keys=True).encode()).hexdigest()
    return {"slug": f"{name}-{suffix}", "title": title, "purpose": purpose, "limits": limits,
            "method": family, "source": url, "fingerprint": fingerprint, "contract": contract,
            "cases": cases, "invalid": invalid}


def shape(node, root, depth=0):
    if not isinstance(node, dict) or depth > 9:
        raise Unsupported("recursive or untyped schema")
    metadata = {"$schema", "$id", "$defs", "definitions", "description", "title", "example", "examples", "default"}
    if "$ref" in node:
        ref = node["$ref"]
        parts = ref.split("/") if isinstance(ref, str) else []
        if (len(parts) != 3 or parts[0] != "#" or parts[1] not in ("$defs", "definitions") or
                parts[2] not in root.get(parts[1], {}) or set(node) - metadata - {"$ref"}):
            raise Unsupported("unsupported reference")
        return shape(root[parts[1]][parts[2]], root, depth + 1)
    kind = node.get("type")
    allowed = {"type"}
    result = {"type": kind}
    if kind == "array":
        allowed.add("items")
        result["items"] = shape(node.get("items"), root, depth + 1)
    elif kind == "object":
        allowed.update(("properties", "required"))
        props, required = node.get("properties", {}), node.get("required", [])
        if (not isinstance(props, dict) or not isinstance(required, list) or
                any(not FIELD.fullmatch(k) for k in props) or any(k not in props for k in required)):
            raise Unsupported("unsupported object")
        result.update(properties={k: shape(v, root, depth + 1) for k, v in sorted(props.items())},
                      required=sorted(required))
    elif kind not in ("boolean", "integer", "number", "string", "null"):
        raise Unsupported("unsupported type")
    if set(node) - allowed - metadata:
        raise Unsupported("schema needs additional validation keywords")
    return result


def example_value(schema):
    kind = schema["type"]
    if kind == "object":
        return {k: example_value(v) for k, v in schema["properties"].items()}
    if kind == "array":
        return [example_value(schema["items"])]
    return {"string": "sample", "integer": 2, "number": .75, "boolean": True, "null": None}[kind]


def required_paths(schema, path=()):
    if schema["type"] == "object":
        for key in schema["required"]:
            yield (*path, key), schema["properties"][key]["type"]
        for key, value in schema["properties"].items():
            yield from required_paths(value, (*path, key))
    if schema["type"] == "array":
        yield from required_paths(schema["items"], (*path, 0))


def response_project(name, url, schema):
    from jsonschema import Draft6Validator
    contract = shape(schema, schema)
    paths = sorted(required_paths(contract), key=lambda item: -len(item[0]))
    if len(paths) < 2 or len(json.dumps(contract)) > 10000:
        raise Unsupported("too little testable structure or oversized schema")
    good = example_value(contract)
    valid = {"valid_shape": True, "problems": []}
    cases = [{"input": {"response": good}, "output": valid}]
    for path, kind in paths[:6]:
        for missing in (True, False):
            bad = copy.deepcopy(good)
            parent = bad
            for part in path[:-1]:
                parent = parent[part]
            issue = {"path": "/" + "/".join(map(str, path))}
            if missing:
                del parent[path[-1]]
                issue["issue"] = "missing field"
            else:
                parent[path[-1]] = None if kind != "null" else False
                issue.update(issue="wrong type", expected=kind)
            cases.append({"input": {"response": bad}, "output": {"valid_shape": False, "problems": [issue]}})
    # Independent oracle, applied only after rejecting external references and unsupported assertions.
    oracle = Draft6Validator(schema)
    if any(oracle.is_valid(c["input"]["response"]) != c["output"]["valid_shape"] for c in cases):
        raise Unsupported("reference validator disagrees with the examples")
    cases[0], cases[1] = cases[1], cases[0]
    return project(name, "response_contract", contract, url, cases, [{}, []],
                   f"Locate missing fields and type mismatches in {name} inference responses before importing them.",
                   "The tool checks the response structure at the cited revision. Source accuracy and model quality require separate evidence.")


def action_project(name, url, metadata):
    if (not 3 <= len(metadata) <= 80 or any(not FIELD.fullmatch(k) or not isinstance(v, dict) for k, v in metadata.items())):
        raise Unsupported("unsupported input metadata")
    keys = sorted(k.lower() for k in metadata)
    if len(set(keys)) != len(keys):
        raise Unsupported("case-ambiguous input names")
    required = sorted(k.lower() for k, v in metadata.items() if v.get("required") is True and "default" not in v)
    candidate = next((k for k in sorted(keys, key=lambda s: (len(s), s)) if len(k) >= 3 and k + "x" not in keys), None)
    if not candidate:
        raise Unsupported("no usable typo witness")
    valid = {k: "sample" for k in required}
    valid[candidate] = "sample"
    typo = candidate + "x"
    bad = dict(valid)
    bad[typo] = bad.pop(candidate)
    cases = [
        {"input": {"with": bad}, "output": {"valid_names": False,
         "missing": [candidate] if candidate in required else [], "unknown": [{"name": typo, "suggestion": candidate}]}},
        {"input": {"with": valid}, "output": {"valid_names": True, "missing": [], "unknown": []}},
        {"input": {"with": {}}, "output": {"valid_names": not required, "missing": required, "unknown": []}},
    ]
    return project(name, "action_inputs", {"inputs": keys, "required": required}, url, cases,
                   [{}, {"with": []}, {"with": {"Name": 1, "name": 2}}],
                   f"Catch misspelled inputs and missing required names in an actions/{name} step before running CI.",
                   "Pass the step's with mapping as JSON. Values are ignored. Runtime behavior and expression expansion belong to the workflow runner.")


FAMILIES = {"response_contract": (inference_sources, response_project), "action_inputs": (action_sources, action_project)}


def passes_contract(spec):
    method = spec["method"]
    if method not in FAMILIES:
        return False
    template = Path(__file__).resolve().parents[1] / "catalog/methods" / (method + ".py")
    evaluate = runpy.run_path(str(template), init_globals={"CONTRACT": spec["contract"]})["evaluate"]
    for case in spec["cases"]:
        if evaluate(case["input"]) != case["output"]:
            return False
    for case in spec["invalid"]:
        try:
            evaluate(case)
        except (ValueError, KeyError, TypeError):
            continue
        return False
    return True


def discover(excluded, history, families=None):
    families = FAMILIES if families is None else families
    fingerprints = {s["fingerprint"] for s in history}
    errors = []
    completed = 0
    for family in sorted(families, key=lambda f: sum(s["method"] == f for s in history)):
        feed, build = families[family]
        try:
            for name, url, data in feed(excluded):
                try:
                    spec = build(name, url, data)
                except Unsupported:
                    continue
                if spec["fingerprint"] in fingerprints or spec["slug"] in excluded:
                    continue
                if not passes_contract(spec):
                    print(f"Skipping {name}: the implementation disagreed with the reference cases")
                    continue
                print(f"Discovered {spec['slug']} from {url}", flush=True)
                return spec
            completed += 1
        except (URLError, TimeoutError, OSError) as exc:
            errors.append(f"{family}: {exc}")
    if errors:
        print("Unavailable sources: " + ", ".join(errors), flush=True)
        if not completed:
            raise RuntimeError("All public discovery sources were unavailable")
    return None
