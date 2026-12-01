from collections import defaultdict
from math import fsum, isfinite


def evaluate(case):
    """Aggregate numeric observations by the grouping columns in the published plan."""
    rows = case["rows"]
    mapping = case.get("columns", {})
    if not isinstance(rows, list) or not isinstance(mapping, dict) or not all(isinstance(v, str) for v in mapping.values()):
        raise ValueError("supply records and an optional column name mapping")
    plan = CONTRACT
    inputs = set(plan["groups"]) | {m["field"] for m in plan["measures"]}
    if set(mapping) - inputs:
        raise ValueError("unknown source column in mapping")
    groups = defaultdict(list)
    for row in rows:
        keys = tuple(row[mapping.get(k, k)] for k in plan["groups"])
        if any(not isinstance(v, str) or not v for v in keys):
            raise ValueError("group identifiers must be non-empty text")
        groups[keys].append(row)
    result = []
    for keys, batch in sorted(groups.items()):
        out = dict(zip(plan["groups"], keys))
        for measure in plan["measures"]:
            key = mapping.get(measure["field"], measure["field"])
            values = []
            for row in batch:
                if isinstance(row[key], bool):
                    raise ValueError("expected a numeric observation")
                n = float(row[key])
                if not isfinite(n):
                    raise ValueError("expected a finite observation")
                values.append(n)
            op = measure["op"]
            if op == "mean":
                number = fsum(values) / len(values)
            elif op == "sum":
                number = fsum(values)
            elif op == "min":
                number = min(values)
            elif op == "max":
                number = max(values)
            else:
                number = len(set(values)) if op == "distinct" else len(values)
            out[measure["out"]] = number
        result.append(out)
    return result
