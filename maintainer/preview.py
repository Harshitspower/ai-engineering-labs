"""Exercise live discovery, project generation, and project tests in a temporary checkout."""
import json
import os
from pathlib import Path
import shutil
import tempfile

from discovery import FAMILIES, discover
from labs import generate

ROOT = Path(__file__).resolve().parents[1]


def main():
    existing = {p.name for p in (ROOT / "projects").iterdir() if p.is_dir()}
    history = [json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "projects").glob("*/source.json")]
    report = ["## Live project discovery preview", ""]
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        shutil.copytree(ROOT / "catalog", root / "catalog")
        (root / "catalog/projects.json").write_text("[]", encoding="utf-8")
        state = {}
        for index, (family, adapter) in enumerate(FAMILIES.items(), 1):
            def find(excluded, prior):
                return discover(existing | excluded, history + prior, {family: adapter})
            generate(root, state, f"2000-01-{index:02}", autonomous=find)
            specs = [json.loads(p.read_text(encoding="utf-8")) for p in (root / "projects").glob("*/source.json")]
            new = next((s for s in specs if s["method"] == family), None)
            if new:
                vectors = json.loads((root / "projects" / new["slug"] / "vectors.json").read_text(encoding="utf-8"))
                report.append(f"- **{new['title']}** passed {len(vectors['cases']) + len(vectors['invalid'])} cases and its command-line example. [Source]({new['source']})")
            else:
                report.append(f"- {family} returned no uncovered eligible interface.")
    summary = "\n".join(report) + "\n"
    print(summary)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as handle:
            handle.write(summary)


if __name__ == "__main__":
    main()
