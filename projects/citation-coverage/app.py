def evaluate(case):
    """Check whether claim-level citations point to known evidence."""
    sources = case["sources"]
    claims = case["claims"]
    if not isinstance(sources, list) or any(not isinstance(s, str) or not s for s in sources):
        raise ValueError("sources must be a list of non-empty source IDs")
    if len(set(sources)) != len(sources):
        raise ValueError("duplicate source ID")
    if not isinstance(claims, list):
        raise ValueError("claims must be a list")
    known = set(sources)
    seen = set()
    rows = []
    for claim in claims:
        identifier, links = claim["id"], claim["citations"]
        if not isinstance(identifier, str) or not identifier or identifier in seen:
            raise ValueError("invalid or duplicate claim ID")
        seen.add(identifier)
        if not isinstance(links, list) or any(not isinstance(s, str) or not s for s in links):
            raise ValueError("invalid citation list")
        missing = sorted(set(links) - known)
        status = "unreferenced" if not links else "unknown_source" if missing else "linked"
        rows.append({"claim": identifier, "status": status, "unknown": missing})
    return {"claims": rows, "linked": sum(r["status"] == "linked" for r in rows), "total": len(rows)}


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=evaluate.__doc__)
    parser.add_argument("input", type=Path, help="Path to a JSON case")
    args = parser.parse_args()
    try:
        result = evaluate(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"Invalid case: {error}\n")
    print(json.dumps(result, indent=2))
