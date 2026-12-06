import math


def evaluate(case):
    """Estimate a numeric target from the named columns in a batch of observations."""
    rows = case["rows"]
    if not isinstance(rows, list):
        raise ValueError("supply a list of observations")
    result = []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f"expected a record in row {i}")
        if {"prediction", "outside_training_range"} & row.keys():
            raise ValueError("rename existing prediction or outside_training_range columns")
        values, outside = [], []
        for field, bounds in zip(CONTRACT["features"], CONTRACT["ranges"], strict=True):
            raw = row[field]
            if isinstance(raw, bool):
                raise ValueError(f"invalid numeric value for {field} in row {i}")
            x = float(raw)
            if not math.isfinite(x):
                raise ValueError(f"nonfinite input in row {i}")
            values.append(x)
            if not bounds[0] <= x <= bounds[1]:
                outside.append(field)
        node = CONTRACT["tree"]
        while isinstance(node, list):
            column, threshold, left, right = node
            node = left if values[column] <= threshold else right
        result.append(dict(row, prediction=node, outside_training_range=outside))
    return result


CONTRACT = {'features': ['X1', 'X2', 'X3', 'X4', 'X5', 'X6', 'X7', 'X8'],
 'ranges': [[0.62, 0.98],
            [514.5, 808.5],
            [245.0, 416.5],
            [110.25, 220.5],
            [3.5, 7.0],
            [2.0, 5.0],
            [0.0, 0.4],
            [0.0, 5.0]],
 'tree': [1,
          661.5,
          [6,
           0.1,
           [0,
            0.79,
            [6, 0.0, 26.775, [0, 0.76, 32.74, 36.3825]],
            [6, 0.0, [2, 294.0, 17.4125, 18.76], [0, 0.82, 23.6185, 26.51816667]]],
           [1,
            588.0,
            [2, 294.0, [6, 0.25, 28.839, 32.2925], [6, 0.25, 32.443, 36.31125]],
            [1, 612.5, [6, 0.25, 25.652, 29.05], [6, 0.25, 37.907, 41.3375]]]],
          [6,
           0.0,
           [1, 759.5, [0, 0.69, 6.9625, 6.21375], 9.595],
           [1,
            759.5,
            [7, 3.0, [6, 0.25, 11.76708333, 14.684], [6, 0.1, 10.9571875, 12.4646875]],
            [0, 0.62, [6, 0.1, 12.858, 14.80291667], [6, 0.1, 15.272, 17.37666667]]]]]}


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
