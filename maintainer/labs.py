import json
from pathlib import Path
from pprint import pformat
import re
import subprocess
import sys
from client_delivery import client_readme, verify_exports


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def generate(root, state, today, discover=None, autonomous=None):
    catalog = root / "catalog"
    specs = json.loads((catalog / "projects.json").read_text(encoding="utf-8"))
    projects = root / "projects"
    projects.mkdir(exist_ok=True)
    specs.extend(state.get("briefs", []))
    history = []
    for origin in sorted(projects.glob("*/source.json")):
        saved = json.loads(origin.read_text(encoding="utf-8"))
        if origin.parent.name != saved["slug"]:
            raise ValueError("Source record is in the wrong project")
        history.append(saved)
        vectors = json.loads((origin.parent / "vectors.json").read_text(encoding="utf-8"))
        specs.append({**saved, **vectors})
    if ((discover or autonomous) and state.get("released_on", "") < today and
            all((projects / spec["slug"]).is_dir() for spec in specs)):
        excluded = {spec["slug"] for spec in specs} | {p.name for p in projects.iterdir() if p.is_dir()}
        brief = discover(excluded) if discover else None
        if brief:
            state.setdefault("briefs", []).append(brief)
            specs.append(brief)
        elif autonomous:
            proposal = autonomous(excluded, history)
            if proposal:
                specs.append(proposal)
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
            if "fingerprint" in spec:
                write_json(folder / "source.json", {k: v for k, v in spec.items() if k not in ("cases", "invalid")})
                if spec["contract"]:
                    src += "\n\nCONTRACT = " + pformat(spec["contract"], width=100) + "\n"
            if spec["method"] == "metric":
                ops = {"sum": "sum", "count": "len", "min": "min", "max": "max"}
                src = f"FIELD = {spec['field']!r}\nAGGREGATE = {ops[spec['operation']]}\n\n\n" + src
            cli = "client_cli.txt" if spec.get("kind") == "client" else "cli.txt"
            src += "\n\n" + (catalog / cli).read_text(encoding="utf-8").lstrip()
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
        if spec.get("kind") == "client":
            verify_exports(folder, spec)
            readme = client_readme(spec, output)
        elif "fingerprint" in spec:
            readme += (f"\nThe bundled example deliberately contains an integration mistake. "
                       "The test vectors include a corrected input and its expected output. "
                       f"[Inspect the upstream interface used to generate this tool]({spec['source']}).\n")
        (folder / "README.md").write_text(readme, encoding="utf-8")
        links.append(f"- [{spec['title']}]({slug}/) — {spec['purpose']}")
    (projects / "README.md").write_text("# Published projects\n\n" + "\n".join(links) + "\n", encoding="utf-8")
