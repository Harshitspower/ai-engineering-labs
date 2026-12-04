def evaluate(case):
    """Compare labeled and extracted fields for a single document."""
    gold, predicted = case["gold"], case["predicted"]
    if not isinstance(gold, dict) or not isinstance(predicted, dict):
        raise ValueError("gold and predicted must be objects")
    if any(not isinstance(v, str) for data in (gold, predicted) for v in data.values()):
        raise ValueError("field values must be strings in the same agreed representation")
    result = {k: [] for k in ("matched", "wrong", "missing", "extra")}
    for name in sorted(gold.keys() | predicted.keys()):
        if name not in gold:
            status = "extra"
        elif name not in predicted:
            status = "missing"
        else:
            status = "matched" if gold[name] == predicted[name] else "wrong"
        result[status].append(name)
    return result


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
