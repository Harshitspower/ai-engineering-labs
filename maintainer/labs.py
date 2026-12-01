import json
from pathlib import Path
import re
import subprocess
import sys


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def generate(root, state, today, discover=None):
    catalog = root / "catalog"
    specs = json.loads((catalog / "projects.json").read_text(encoding="utf-8"))
    projects = root / "projects"
    projects.mkdir(exist_ok=True)
    specs.extend(state.get("briefs", []))
    if (discover and state.get("released_on", "") < today and
            all((projects / spec["slug"]).is_dir() for spec in specs)):
        brief = discover({spec["slug"] for spec in specs})
        if brief:
            state.setdefault("briefs", []).append(brief)
            specs.append(brief)
    seen = set()
    links = []
    for spec in specs:
        slug = spec["slug"]
        if not re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", slug) or slug in seen:
            raise ValueError("invalid or duplicate project slug")
        seen.add(slug)
        folder = projects / slug
        if not folder.exists() and state.get("released_on", "") < today:
            if not re.fullmatch("[a-z_]+", spec["method"]):
                raise ValueError("invalid method")
            folder.mkdir()
            src = (catalog / "methods" / (spec["method"] + ".py")).read_text(encoding="utf-8")
            if spec["method"] == "metric":
                ops = {"sum": "sum", "count": "len", "min": "min", "max": "max"}
                src = f"FIELD = {spec['field']!r}\nAGGREGATE = {ops[spec['operation']]}\n\n\n" + src
            src += "\n\n" + (catalog / "cli.txt").read_text(encoding="utf-8").lstrip()
            (folder / "app.py").write_text(src, encoding="utf-8")
            (folder / "test_app.py").write_text((catalog / "test_template.txt").read_text(encoding="utf-8"), encoding="utf-8")
            write_json(folder / "example.json", spec["cases"][0]["input"])
            write_json(folder / "vectors.json", {k: spec[k] for k in ("cases", "invalid")})
            state["released_on"] = today
        if not folder.is_dir():
            continue
        subprocess.run([sys.executable, "-m", "unittest", "-v"], cwd=folder, check=True, timeout=30)
        output = subprocess.check_output([sys.executable, "app.py", "example.json"], cwd=folder, text=True, timeout=30)
        if json.loads(output) != spec["cases"][0]["output"]:
            raise ValueError(f"{slug}: CLI output differs from reference")
        readme = (f"# {spec['title']}\n\n{spec['purpose']}\n\n## Run\n\n"
                  "```sh\npython app.py example.json\npython -m unittest -v\n```\n\n"
                  f"## Worked example\n\n```json\n{output.strip()}\n```\n\n{spec['limits']}\n")
        (folder / "README.md").write_text(readme, encoding="utf-8")
        links.append(f"- [{spec['title']}]({slug}/) — {spec['purpose']}")
    (projects / "README.md").write_text("# Published projects\n\n" + "\n".join(links) + "\n", encoding="utf-8")
