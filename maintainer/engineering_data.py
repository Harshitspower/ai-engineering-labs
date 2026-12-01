"""Find openly licensed numerical engineering tasks and fit a small, portable regression tree."""
import csv
import hashlib
import io
import json
import math
import re
from statistics import mean, median
from urllib.error import HTTPError
from urllib.parse import urlsplit

from public_sources import read

HOST = "https://archive.ics.uci.edu"
TOPICS = {"energy", "efficiency", "power", "noise", "electricity", "emission", "turbine", "thermal", "appliances",
          "manufacturing", "productivity", "production", "hydrodynamics", "photovoltaic", "solar", "cooling"}
OUT_OF_SCOPE = {"human", "patient", "employee", "worker", "stock", "medical", "health", "student", "nuclear", "fault",
                "attack", "security", "weapon", "military", "intrusion", "diagnosis", "cancer", "mortality"}


def fit_tree(rows, depth=0):
    targets = [y for _, y in rows]
    leaf = round(mean(targets), 8)
    if depth == 5 or len(rows) < 16 or min(targets) == max(targets):
        return leaf
    total = sum(targets)
    best_gain, split = 0.0, None
    for column in range(len(rows[0][0])):
        ordered = sorted((x[column], y) for x, y in rows)
        left = 0.0
        step = max(1, len(rows) // 48)
        for count, (value, y) in enumerate(ordered[:-1], 1):
            left += y
            remaining = len(rows) - count
            if min(count, remaining) < 8 or count % step or value == ordered[count][0]:
                continue
            gain = (left / count - (total - left) / remaining) ** 2 * count * remaining / len(rows)
            if gain > best_gain:
                best_gain, split = gain, (column, value)
    if split is None:
        return leaf
    column, cut = split
    return [column, cut, fit_tree([(x, y) for x, y in rows if x[column] <= cut], depth + 1),
            fit_tree([(x, y) for x, y in rows if x[column] > cut], depth + 1)]


def reference_prediction(node, values):
    if isinstance(node, list):
        col, cut, left, right = node
        return reference_prediction(left if values[col] <= cut else right, values)
    return node


def train(data, features, target):
    source = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
    if not 160 <= len(source) <= 15000:
        return None
    rows = []
    for row in source:
        try:
            x = tuple(float(row[k]) for k in features)
            y = float(row[target])
        except (ValueError, TypeError, KeyError):
            continue
        if all(math.isfinite(v) and abs(v) < 1e12 for v in (*x, y)):
            rows.append((x, y))
    if len(rows) < .95 * len(source):
        return None
    boundary = len(rows) * 4 // 5
    test = rows[boundary:]
    held_inputs = {x for x, _ in test}
    training = [(x, y) for x, y in rows[:boundary] if x not in held_inputs]
    if len(training) < 100 or len(held_inputs) < 30:
        return None
    tree = fit_tree(training)
    baseline = median(y for _, y in training)
    baseline_mae = mean(abs(y - baseline) for _, y in test)
    model_mae = mean(abs(y - reference_prediction(tree, x)) for x, y in test)
    if baseline_mae <= 0 or model_mae >= baseline_mae * .85:
        return None
    ranges = [[min(x[i] for x, _ in training), max(x[i] for x, _ in training)] for i in range(len(features))]
    return ({"features": features, "ranges": ranges, "tree": tree},
            {"source_rows": len(source), "train_rows": len(training), "test_rows": len(test),
             "baseline_mae": baseline_mae, "model_mae": model_mae, "csv_sha256": hashlib.sha256(data).hexdigest()},
            [test[0][0], test[len(test) // 2][0], test[-1][0]])


def slug_for(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:65].rstrip("-") + "-estimator"


def candidate_resource(url, limit):
    try:
        return read(url, limit)
    except HTTPError as exc:
        if exc.code not in (404, 410):
            raise
    except ValueError:
        # The asset is larger than the generator can process during a scheduled run.
        pass
    return None


def model_candidates(excluded, history):
    entries = json.loads(read(HOST + "/api/datasets/list?filter=python"))["data"]
    def relevance(entry):
        words = set(re.findall("[a-z]+", entry["name"].lower()))
        return len(words & TOPICS) if not words & OUT_OF_SCOPE else 0
    seen = {s.get("source_id") for s in history}
    for entry in sorted(entries, key=lambda e: (-relevance(e), e["id"])):
        slug = slug_for(entry["name"])
        if not relevance(entry) or slug in excluded or f"uci-{entry['id']}" in seen:
            continue
        number = entry["id"]
        if type(number) is not int:
            continue
        raw = candidate_resource(f"{HOST}/api/dataset?id={number}", 250000)
        meta = json.loads(raw).get("data") if raw else None
        if (not isinstance(meta, dict) or "Regression" not in (meta.get("tasks") or []) or meta.get("demographics") or
                not 160 <= (meta.get("num_instances") or 0) <= 15000 or
                (meta.get("additional_info") or {}).get("recommended_data_splits") or
                any("series" in c.lower() or "sequential" in c.lower() for c in meta.get("characteristics") or [])):
            continue
        variables = meta.get("variables") or []
        fs = [v for v in variables if v.get("role") == "Feature"]
        ts = [v for v in variables if v.get("role") == "Target" and v.get("type") in {"Continuous", "Integer", "Real"}]
        if (not 2 <= len(fs) <= 30 or not ts or any(v.get("type") not in {"Continuous", "Integer", "Real"} for v in fs)
                or any(v.get("demographic") for v in variables)):
            continue
        url = meta.get("repository_url") or ""
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.netloc != "archive.ics.uci.edu" or not parsed.path.startswith(f"/dataset/{number}/"):
            continue
        page = (candidate_resource(url, 1500000) or b"").decode("utf-8")
        if not re.search(r'href="https://creativecommons.org/licenses/by/4\.0/(?:legalcode)?"[^>]*>Creative Commons Attribution 4\.0 International', page):
            continue
        data_url = f"{HOST}/static/public/{number}/data.csv"
        if meta.get("data_url") != data_url:
            continue
        target = ts[0]
        features = [v["name"] for v in fs]
        if (len(set(features)) != len(features) or any(len(f) > 80 or "\n" in f or "|" in f for f in features)
                or target["name"] in features):
            continue
        data = candidate_resource(data_url, 6_000_000)
        if not data:
            continue
        try:
            fitted = train(data, features, target["name"])
        except (csv.Error, UnicodeError):
            continue
        if not fitted:
            continue
        contract, benchmark, examples = fitted
        cases = []
        for x in examples:
            row = dict(zip(features, x))
            outside = [k for k, n, (a, b) in zip(features, x, contract["ranges"]) if not a <= n <= b]
            cases.append({"input": {"rows": [row]}, "output": [dict(row, prediction=reference_prediction(contract["tree"], x), outside_training_range=outside)]})
        label = (target.get("description") or target["name"]).strip()
        if len(label) > 80:
            label = target["name"]
        benchmark["target"] = target["name"]
        bench = (f"On {benchmark['test_rows']} held-out source rows, mean absolute error was {benchmark['model_mae']:.4g} "
                 f"versus {benchmark['baseline_mae']:.4g} for the training median. The first 80% of usable records "
                 "supplied training candidates. Exact feature vectors present in the last 20% were excluded from training. "
                 "This single-dataset measurement does not establish performance at a new site.")
        yield {"slug": slug, "method": "batch_predict", "kind": "client", "family": "prediction",
               "title": meta["name"] + " Batch Estimator", "source_id": f"uci-{number}", "source": url,
               "fingerprint": f"uci-{number}-regression", "purpose": f"Estimate {label} for a batch of observations and export a scored table.",
               "limits": bench, "contract": contract, "benchmark": benchmark,
               "attribution": ", ".join(meta.get("creators") or []) or "UCI Machine Learning Repository",
               "data_url": data_url, "fields": [[v["name"], v.get("description") or v["name"], v.get("units") or ""] for v in fs],
               "cases": cases + [{"input": {"rows": []}, "output": []}],
               "invalid": [{"rows": [{}]}, {"rows": [{**cases[0]["input"]["rows"][0], features[0]: "unknown"}]}],
               "usage": "Supply one row per observation using the source columns below. The output keeps the input columns, adds prediction and lists features outside the training range. Predictions use the target's original unit."}
