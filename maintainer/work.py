"""Build a tested patch in a clean checkout. No repository write credentials are needed."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys

from contracts import example
from briefs import next_brief
from client_projects import find_client_project
from labs import generate, write_json

CATALOG = Path(__file__).resolve().parents[1] / "catalog"
SOURCES = {
    "companyai-document-intelligence": "companyai_demo/__main__.py",
    "retrieval-eval-lab": "evaluate.py",
    "llm-usage-audit": "audit.py",
    "streamed-review-client": "replay.mjs",
}


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root)


def maintain(root, repo, state):
    source = SOURCES[repo]
    path = root / source
    doc = root / "docs/example-output.md"
    primary = CATALOG / "changes" / (repo + ".json")
    feature = json.loads(primary.read_text(encoding="utf-8"))
    queue = [primary, *sorted(primary.parent.glob(repo + "--*.json"))]
    applied = state.setdefault("applied", [])
    for entry in queue:
        item = json.loads(entry.read_text(encoding="utf-8"))
        if item["id"] in applied:
            continue
        if item["file"] != source:
            raise ValueError("Unexpected recipe target")
        content = path.read_text(encoding="utf-8")
        for old, new in item["edits"]:
            if content.count(old) != 1:
                raise ValueError(f"Recipe {item['id']} no longer matches {source}")
            content = content.replace(old, new)
        path.write_text(content, encoding="utf-8")
        applied.append(item["id"])
        break

    if source.endswith(".py"):
        subprocess.run([sys.executable, "-m", "ruff", "check", "--no-cache", "--isolated", "--select", "I001,F401",
                        "--fix", source], cwd=root, check=True)
    else:
        lines = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join(line.rstrip() for line in lines).rstrip() + "\n", encoding="utf-8")

    command, report = example(root, repo, feature["args"])
    doc.parent.mkdir(exist_ok=True)
    doc.write_text(f"# Verified CLI example\n\nRun the bundled synthetic case from the repository root.\n\n"
                   f"```sh\n{command}\n```\n\n## Output\n\n```json\n{json.dumps(report, indent=2, ensure_ascii=False)}\n```\n\n"
                   f"## Automation\n\n`{feature['args']}` — {feature['desc']}\n", encoding="utf-8")
    readme = root / "README.md"
    contents = readme.read_text(encoding="utf-8")
    if "(docs/example-output.md)" not in contents:
        readme.write_text(contents.rstrip() + "\n\n[View the verified CLI example and its output](docs/example-output.md).\n", encoding="utf-8")
    return [source, "docs/example-output.md", "README.md"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--repo", choices=[*SOURCES, "ai-engineering-labs"], required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--discover", action="store_true", help="Discover new projects from public engineering interfaces")
    args = parser.parse_args()
    root = args.root.resolve()
    if git(root, "status", "--porcelain").strip():
        raise ValueError("Use a clean checkout")
    statefile = root / ".portfolio/state.json"
    state = json.loads(statefile.read_text(encoding="utf-8")) if statefile.exists() else {}
    if args.repo == "ai-engineering-labs":
        day = datetime.now(timezone(timedelta(hours=5, minutes=30))).date().isoformat()
        subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(CATALOG.parent / "maintainer")], check=True)
        generate(root, state, day, next_brief if args.discover else None, find_client_project if args.discover else None)
        outputs = ["projects"]
    else:
        outputs = maintain(root, args.repo, state)
    statefile.parent.mkdir(exist_ok=True)
    write_json(statefile, state)
    git(root, "add", "--", ".portfolio/state.json", *outputs)
    git(root, "diff", "--cached", "--check")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(git(root, "diff", "--cached", "--binary", "--no-ext-diff"))
    print(f"{args.repo}: {args.out.stat().st_size} patch bytes")


if __name__ == "__main__":
    main()
