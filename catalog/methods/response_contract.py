"""Inspect an inference response against the structural contract bundled below."""
import math


def inspect_value(schema, value, path, problems):
    kind = schema["type"]
    valid = {
        "object": isinstance(value, dict), "array": isinstance(value, list),
        "string": isinstance(value, str), "boolean": type(value) is bool, "null": value is None,
        "integer": type(value) is int or (type(value) is float and value.is_integer()),
        "number": type(value) is int or (type(value) is float and math.isfinite(value)),
    }[kind]
    if not valid:
        problems.append({"path": path, "issue": "wrong type", "expected": kind})
        return
    if kind == "object":
        for name in schema["required"]:
            if name not in value:
                problems.append({"path": path + "/" + name, "issue": "missing field"})
        for name, child in schema["properties"].items():
            if name in value:
                inspect_value(child, value[name], path + "/" + name, problems)
    elif kind == "array":
        for index, item in enumerate(value):
            inspect_value(schema["items"], item, f"{path}/{index}", problems)


def evaluate(case):
    """Find missing fields and wrong JSON types in a response. Paths are JSON pointers."""
    if not isinstance(case, dict) or "response" not in case:
        raise ValueError("supply a JSON object containing response")
    problems = []
    inspect_value(CONTRACT, case["response"], "", problems)
    return {"valid_shape": not problems, "problems": problems}
