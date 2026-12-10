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


CONTRACT = {'features': ['AT', 'V', 'AP', 'RH'],
 'ranges': [[1.81, 37.11], [25.36, 81.56], [993.31, 1033.3], [25.89, 100.16]],
 'tree': [0,
          19.15,
          [0,
           12.63,
           [0,
            9.8,
            [0, 7.2, [0, 4.83, 488.65160714, 485.07741259], [0, 8.89, 481.05714734, 477.99802691]],
            [0,
             11.77,
             [3, 92.11, 475.96685315, 471.69965217],
             [1, 41.39, 472.7933871, 468.86442308]]],
           [0,
            15.79,
            [0, 14.29, [1, 45.51, 468.58090909, 464.5692], [1, 46.63, 465.00470284, 460.19305556]],
            [1,
             46.18,
             [0, 17.67, 462.54746429, 460.12986207],
             [1, 58.41, 456.14866667, 451.80039735]]]],
          [0,
           24.59,
           [0,
            21.64,
            [3,
             70.55,
             [1, 56.65, 457.14185897, 450.82707317],
             [1, 67.25, 450.01654589, 443.65647059]],
            [1,
             66.44,
             [3, 75.45, 447.78599138, 443.77237805],
             [3, 64.78, 444.30833333, 439.01887273]]],
           [1,
            66.86,
            [1,
             66.17,
             [2, 1007.37, 437.87465278, 442.45512232],
             [2, 1006.07, 431.817, 435.66142857]],
            [0,
             26.26,
             [3, 70.16, 440.11906667, 435.45258065],
             [2, 1009.39, 432.64267857, 434.50615542]]]]]}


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
