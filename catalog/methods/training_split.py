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
