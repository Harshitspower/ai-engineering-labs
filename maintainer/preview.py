"""Exercise live discovery, project generation, and project tests in a temporary checkout."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import argparse

from discovery import FAMILIES, discover
from client_projects import find_client_project
from labs import generate

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--interfaces", action="store_true", help="Preview the original interface checkers")
    parser.add_argument("--bundle", type=Path, help="Write the verified projects to a new directory")
    args = parser.parse_args()
    existing = {p.name for p in (ROOT / "projects").iterdir() if p.is_dir()}
    history = [json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "projects").glob("*/source.json")]
    report = ["## Live project discovery preview", ""]
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        shutil.copytree(ROOT / "catalog", root / "catalog")
        (root / "catalog/projects.json").write_text("[]", encoding="utf-8")
        state = {}
        families = list(FAMILIES) if args.interfaces else ["retrieval", "export", "training", "community", "prediction"]
        for index, family in enumerate(families, 1):
            def find(excluded, prior):
                if args.interfaces:
                    return discover(existing | excluded, history + prior, {family: FAMILIES[family]})
                return find_client_project(existing | excluded, history + prior, [family])
            generate(root, state, f"2000-01-{index:02}", autonomous=find)
            specs = [json.loads(p.read_text(encoding="utf-8")) for p in (root / "projects").glob("*/source.json")]
            new = next((s for s in specs if s.get("family", s["method"]) == family), None)
            if new:
                vectors = json.loads((root / "projects" / new["slug"] / "vectors.json").read_text(encoding="utf-8"))
                report.append(f"- **{new['title']}** passed {len(vectors['cases']) + len(vectors['invalid'])} cases and its command-line example. [Source]({new['source']})")
                if "benchmark" in new:
                    b = new["benchmark"]
                    report.append(f"  Held-out MAE {b['model_mae']:.4g}, baseline {b['baseline_mae']:.4g}, {b['test_rows']} observations.")
            else:
                report.append(f"- {family} returned no eligible new project.")
        if args.bundle and any((root / "projects").glob("*/source.json")):
            shutil.copytree(root / "projects", args.bundle, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    summary = "\n".join(report) + "\n"
    print(summary)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as handle:
            handle.write(summary)


if __name__ == "__main__":
    main()
