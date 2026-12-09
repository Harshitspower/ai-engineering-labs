import hashlib
import json
from collections import defaultdict
from math import floor, isfinite


def evaluate(case):
    """Assign labeled groups to repeatable training and test partitions."""
    rows = case["rows"]
    label_key = case.get("label_column", "label")
    group_key = case.get("group_column", "id")
    seed = case.get("seed", "split-1")
    fraction = case.get("test_fraction", .2)
    if not isinstance(rows, list) or not all(isinstance(x, str) and x for x in (label_key, group_key, seed)):
        raise ValueError("supply records, column names, and a non-empty seed")
    if type(fraction) not in (int, float) or not isfinite(fraction) or not 0 < fraction < 1:
        raise ValueError("test_fraction must be between 0 and 1")
    labels = {}
    by_label = defaultdict(set)
    for row in rows:
        label, group = row[label_key], row[group_key]
        if any(type(x) not in (int, str) or x == "" for x in (label, group)):
            raise ValueError("labels and groups must be non-empty strings or integers")
        if "split" in row or (group in labels and labels[group] != label):
            raise ValueError("existing split column or conflicting labels in one group")
        labels[group] = label
        by_label[label].add(group)
    def order(group):
        return hashlib.sha256(json.dumps([seed, group], ensure_ascii=False).encode()).digest()
    held_out = set()
    for groups in by_label.values():
        if len(groups) > 1:
            count = min(len(groups) - 1, max(1, floor(len(groups) * fraction + .5)))
            held_out.update(sorted(groups, key=order)[:count])
    return [dict(row, split="test" if row[group_key] in held_out else "train") for row in rows]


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
