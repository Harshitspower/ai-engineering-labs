from collections import defaultdict
from fractions import Fraction


def evaluate(case):
    """Fuse ranked retrieval results per query using weighted reciprocal rank fusion."""
    rows = case["rows"]
    k = case.get("k", 60)
    weights = case.get("weights", {})
    if type(k) is not int or not 0 <= k <= 1000000 or not isinstance(weights, dict):
        raise ValueError("k must be a nonnegative integer and weights must be a mapping")
    if not isinstance(rows, list):
        raise ValueError("supply a list of ranked rows")
    best = {}
    for row in rows:
        query, source, doc = (row[name] for name in ("query", "source", "document"))
        namespace = row.get("namespace", "")
        if any(not isinstance(x, str) or not x for x in (query, source, doc)) or not isinstance(namespace, str):
            raise ValueError("query, source and document must be non-empty strings")
        rank = row["rank"]
        if isinstance(rank, str) and rank.isascii() and rank.isdigit():
            rank = int(rank)
        if type(rank) is not int or rank < 1:
            raise ValueError("ranks start at 1")
        key = query, namespace, doc, source
        best[key] = min(rank, best.get(key, rank))
    if set(weights) - {source for _, _, _, source in best}:
        raise ValueError("weight supplied for an unknown source")
    scale = {}
    for source, number in weights.items():
        try:
            weight = Fraction(str(number))
        except (ValueError, ZeroDivisionError) as exc:
            raise ValueError("weights must be finite positive numbers") from exc
        if not 0 < weight <= 1000000:
            raise ValueError("weights must be positive and at most one million")
        scale[source] = weight
    groups = defaultdict(lambda: defaultdict(Fraction))
    for (query, namespace, doc, source), rank in best.items():
        groups[query][namespace, doc] += Fraction(scale.get(source, 1), k + rank)
    result = []
    for query, scores in sorted(groups.items()):
        for rank, ((namespace, doc), score) in enumerate(sorted(scores.items(), key=lambda pair: (-pair[1], pair[0])), 1):
            result.append({"query": query, "rank": rank, "document": doc, "namespace": namespace, "score": round(float(score), 12)})
    return result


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
