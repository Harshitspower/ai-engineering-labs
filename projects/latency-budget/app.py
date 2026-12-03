from math import ceil, isfinite


def evaluate(case):
    """Summarize end-to-end latency using nearest-rank percentiles."""
    limit = case["budget_ms"]
    samples = case["durations_ms"]
    def duration(value):
        return type(value) in (int, float) and isfinite(value) and value >= 0
    if not duration(limit) or not isinstance(samples, list) or not samples or not all(map(duration, samples)):
        raise ValueError("supply a finite budget and at least one non-negative duration")
    ordered = sorted(samples)
    return {"samples": len(samples), "budget_ms": limit,
            "p50_ms": ordered[ceil(len(samples) * .5) - 1],
            "p95_ms": ordered[ceil(len(samples) * .95) - 1],
            "above_budget": sum(x > limit for x in samples)}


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
