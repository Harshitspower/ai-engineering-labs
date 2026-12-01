"""Check a GitHub Action step's with mapping against its declared interface."""
from difflib import get_close_matches


def evaluate(case):
    """List missing input names and suggest declared names for misspellings."""
    if not isinstance(case, dict) or not isinstance(case.get("with"), dict):
        raise ValueError("supply the with mapping from one action step")
    supplied = set()
    for key in case["with"]:
        if not isinstance(key, str) or key.lower() in supplied:
            raise ValueError("input names must be unique ignoring case")
        supplied.add(key.lower())
    declared, required = CONTRACT["inputs"], CONTRACT["required"]
    unknown = []
    for name in sorted(supplied.difference(declared)):
        matches = get_close_matches(name, declared, n=1, cutoff=.65)
        unknown.append({"name": name, "suggestion": matches[0] if matches else None})
    missing = sorted(set(required) - supplied)
    return {"valid_names": not missing and not unknown, "missing": missing, "unknown": unknown}
