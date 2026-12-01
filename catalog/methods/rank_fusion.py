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
