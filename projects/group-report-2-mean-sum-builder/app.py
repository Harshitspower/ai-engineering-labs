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


CONTRACT = {'groups': ['Company', 'Region'],
 'measures': [{'field': 'Count', 'op': 'mean', 'out': 'Count'},
              {'field': 'Amount', 'op': 'sum', 'out': 'Amount'}]}


def read_records(path):
    import csv
    import json

    ext = path.suffix.lower()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        if ext == ".csv":
            table = csv.DictReader(handle)
            if not table.fieldnames or len(set(table.fieldnames)) != len(table.fieldnames):
                raise ValueError("CSV needs a header with unique columns")
            rows = list(table)
            if any(None in row or None in row.values() for row in rows):
                raise ValueError("CSV row length differs from header")
            return {"rows": rows}
        if ext == ".jsonl":
            return {"rows": [json.loads(line) for line in handle if line.strip()]}
        if ext != ".json":
            raise ValueError("expected a CSV, JSONL, or JSON file")
        value = json.load(handle)
    if isinstance(value, dict) and "rows" in value:
        return value
    if isinstance(value, dict) and isinstance(value.get("data"), list):
        return {"rows": value["data"]}
    return {"rows": value}


def write_records(rows, path):
    import csv
    import json
    import os
    from pathlib import Path
    import tempfile

    ext = path.suffix.lower()
    if ext not in {".csv", ".jsonl", ".json"}:
        raise ValueError("choose a .csv, .jsonl, or .json output")
    # Link into place only after a complete write. A pre-existing output is kept.
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
    try:
        with temp.open("w", encoding="utf-8", newline="") as handle:
            if ext == ".json":
                json.dump(rows, handle, ensure_ascii=False, indent=2, allow_nan=False)
                handle.write("\n")
            elif ext == ".jsonl":
                for row in rows:
                    handle.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
            else:
                fields = dict.fromkeys(k for row in rows for k in row)
                def cell(v):
                    if isinstance(v, (dict, list)):
                        return json.dumps(v, ensure_ascii=False, allow_nan=False)
                    if isinstance(v, str) and (v.lstrip().startswith(("=", "+", "-", "@")) or v.startswith(("\t", "\r", "\n"))):
                        return "'" + v
                    return v
                writer = csv.writer(handle)
                if fields:
                    writer.writerow([cell(k) for k in fields])
                for row in rows:
                    writer.writerow([cell(row.get(k)) for k in fields])
        os.link(temp, path)
    finally:
        temp.unlink(missing_ok=True)


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=evaluate.__doc__)
    parser.add_argument("input", type=Path, help="CSV, JSONL, or JSON input file")
    parser.add_argument("--output", type=Path, help="New .csv, .jsonl, or .json output file")
    parser.add_argument("--options", type=Path, help="Optional JSON object of tool settings")
    args = parser.parse_args()
    try:
        case = read_records(args.input)
        if args.options:
            opts = json.loads(args.options.read_text(encoding="utf-8-sig"))
            if not isinstance(opts, dict) or "rows" in opts:
                raise ValueError("options must be an object with no rows field")
            case.update(opts)
        result = evaluate(case)
        if args.output:
            write_records(result, args.output)
        else:
            print(json.dumps(result, indent=2, ensure_ascii=True, allow_nan=False))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, f"Could not produce output: {exc}\n")
