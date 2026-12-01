"""Select a project from a documented workflow need or an independently benchmarked dataset."""
import json
import re
import runpy
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode

from engineering_data import model_candidates
from community_plans import community_candidates
from public_sources import read

REPOS = ("langfuse/langfuse", "mlflow/mlflow", "qdrant/qdrant", "argilla-io/argilla",
         "deepset-ai/haystack", "run-llama/llama_index", "infiniflow/ragflow", "HumanSignal/label-studio")
# Queries find reported needs. A separate acceptance predicate checks that the deliverable fits.
QUERIES = {"retrieval": '"reciprocal rank fusion" in:title', "training": 'stratification in:title',
           "export": 'dataset export in:title csv in:body'}
SLUGS = {"retrieval": "hybrid-search-rank-fusion", "training": "grouped-stratified-training-split",
         "export": "evaluation-dataset-exporter"}


def qualifies(family, title, body):
    t, b = title.casefold(), body.casefold()
    if family == "retrieval":
        return "reciprocal rank fusion" in t and any(x in t for x in ("weight", " k ", "tie", "parameter"))
    if family == "training":
        return "stratif" in t and any(x in t + " " + b for x in ("training", "train_test_split", "train/test", "test set"))
    return ("dataset" in t and "export" in t and any(x in t for x in ("csv", "json", "jsonl"))
            and not any(x in t for x in ("error", "crash", "garbled", "image", "video")))


def evidence(family):
    query = "is:issue " + " ".join("repo:" + repo for repo in REPOS) + " " + QUERIES[family]
    url = "https://api.github.com/search/issues?" + urlencode({"q": query, "per_page": 35})
    found = []
    for issue in json.loads(read(url))["items"]:
        if "pull_request" in issue:
            continue
        repo = issue["repository_url"].removeprefix("https://api.github.com/repos/")
        if repo.casefold() not in {r.casefold() for r in REPOS} or type(issue["number"]) is not int:
            continue
        if qualifies(family, issue["title"], issue.get("body") or ""):
            weight = 1 + min(10, issue.get("comments", 0)) + min(20, issue.get("reactions", {}).get("+1", 0))
            found.append((weight, f"https://github.com/{repo}/issues/{issue['number']}"))
    return [url for _, url in sorted(found, key=lambda pair: (-pair[0], pair[1]))[:3]]


def issue_project(family, sources):
    if not sources:
        return None
    row = {"query": "delivery", "source": "lexical", "document": "A", "rank": 1}
    if family == "retrieval":
        example = [row, dict(row, document="B", rank=2), dict(row, source="vector", document="B")]
        std = {"query": "delivery", "namespace": ""}
        cases = [
            ({"rows": example, "k": 1}, [dict(std, rank=1, document="B", score=.833333333333), dict(std, rank=2, document="A", score=.5)]),
            ({"rows": [row, row], "k": 0}, [dict(std, rank=1, document="A", score=1.0)]),
            ({"rows": [dict(row, document="B"), row], "k": 0}, [dict(std, rank=1, document="A", score=1.0), dict(std, rank=2, document="B", score=1.0)]),
            ({"rows": [row, dict(row, source="vector", document="B")], "weights": {"vector": 2}, "k": 1},
             [dict(std, rank=1, document="B", score=1.), dict(std, rank=2, document="A", score=.5)])]
        invalid = [{"rows": [dict(row, rank=0)]}, {"rows": [row], "weights": {"lexical": -1}}, {"rows": [row], "weights": {"other": 1}}]
        method, title = "rank_fusion", "Hybrid Search Rank Fusion"
        purpose = "Merge ranked results from several retrievers into one deterministic result list for each query."
        usage = ("Provide query, source, document and rank (starting at 1). An optional namespace distinguishes documents with identical IDs. "
                 "Use a JSON options file to set k (default 60) and positive weights by source. Each source contributes weight / (k + rank).")
        limits = "Duplicate hits from one source count once at their best rank. Ties are resolved by namespace and document ID."
    elif family == "training":
        a, b = {"id": "a", "label": "yes"}, {"id": "b", "label": "yes"}
        c = {"id": "c", "label": "rare"}
        # The fixed reference split is independently specified for the bundled seed.
        cases = [({"rows": [a, b, c, dict(a, page=2)]},
                  [dict(a, split="test"), dict(b, split="train"), dict(c, split="train"), dict(a, page=2, split="test")]),
                 ({"rows": [c]}, [dict(c, split="train")]), ({"rows": []}, [])]
        invalid = [{"rows": [a, dict(a, label="no")]}, {"rows": [dict(a, split="old")]}, {"rows": [a], "test_fraction": 1}]
        method, title = "training_split", "Grouped Stratified Training Split"
        purpose = "Build a labeled train/test manifest while keeping repeated records from the same group together."
        usage = ("Provide id and label columns. To keep all pages of a document together, set group_column to the document ID field. "
                 "Options include label_column, group_column, seed and test_fraction. Filter the resulting split column to obtain each partition.")
        limits = "Allocations use group counts within each label. Single-group labels stay in training. A group with conflicting labels requires correction."
    else:
        items = [{"id": "007", "input": {"question": "कब?"}, "expectedOutput": "आज", "literal": "=1+2"},
                 {"id": "008", "input": ["one", "two"], "metadata": {"version": 2}}]
        cases = [({"rows": items}, items), ({"rows": items, "columns": ["id", "expectedOutput"]},
                 [{"id": "007", "expectedOutput": "आज"}, {"id": "008", "expectedOutput": None}]), ({"rows": []}, [])]
        invalid = [{"rows": ["not a record"]}, {"rows": items, "columns": ["absent"]}, {"rows": items, "columns": ["id", "id"]}]
        method, title = "dataset_export", "Evaluation Dataset Exporter"
        purpose = "Convert evaluation dataset records into portable CSV, JSONL or JSON files while retaining nested examples and Unicode."
        usage = ("Read a JSON array, an exported API page with a data array, CSV, or JSONL. Use a JSON options file with a columns list to select fields. "
                 "JSONL preserves nested objects, nulls and lists. CSV represents nested values as JSON text.")
        limits = "Supply the downloaded records or each exported page. The tool works offline and reads only the file you select."
    return {"slug": SLUGS[family], "family": family, "kind": "client", "method": method, "title": title,
            "purpose": purpose, "usage": usage, "limits": limits, "source": sources[0], "evidence": sources,
            "fingerprint": "workflow-" + method, "contract": {},
            "cases": [{"input": c, "output": out} for c, out in cases], "invalid": invalid}


def matches_examples(spec):
    templates = Path(__file__).resolve().parents[1] / "catalog/methods"
    methods = {"rank_fusion", "dataset_export", "training_split", "batch_predict", "cohort_report"}
    if spec["method"] not in methods:
        return False
    fn = runpy.run_path(str(templates / (spec["method"] + ".py")), init_globals={"CONTRACT": spec["contract"]})["evaluate"]
    if any(fn(v["input"]) != v["output"] for v in spec["cases"]):
        return False
    for bad in spec["invalid"]:
        try:
            fn(bad)
        except (ValueError, KeyError, TypeError):
            continue
        return False
    return True


def find_client_project(excluded, history, families=None):
    families = families or ("retrieval", "prediction", "community", "export", "training")
    known = {s["fingerprint"] for s in history}
    failures = []
    eligible = 0
    for family in sorted(families, key=lambda f: sum(s.get("family") == f for s in history)):
        if family in SLUGS and SLUGS[family] in excluded:
            continue
        eligible += 1
        try:
            if family == "prediction":
                candidates = model_candidates(excluded, history)
            elif family == "community":
                candidates = community_candidates(excluded, history)
            else:
                candidates = [issue_project(family, evidence(family))]
            for spec in candidates:
                if (spec and spec["slug"] not in excluded and spec["fingerprint"] not in known and matches_examples(spec)):
                    print(f"Selected {spec['slug']} from {spec['source']}", flush=True)
                    return spec
        except (OSError, URLError, TimeoutError) as exc:
            print(f"Source unavailable for {family}: {exc}", flush=True)
            failures.append(family)
    if failures and len(failures) == eligible:
        raise RuntimeError("All eligible client project sources were unavailable")
    return None
