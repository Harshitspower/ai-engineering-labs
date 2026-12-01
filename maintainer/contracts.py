"""Exercise the same public entry points that appear in the published guides."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def execute(root, args, expected=0):
    result = subprocess.run(args, cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=90)
    if result.returncode != expected:
        raise RuntimeError(f"{args[1:]} exited {result.returncode}, expected {expected}\n{result.stderr}\n{result.stdout}")
    return result.stdout


def example(root, repo, feature):
    py = sys.executable
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        if repo == "streamed-review-client":
            execute(root, ["node", "--test", "test.mjs"])
            base = ["node", "replay.mjs"]
            events = [json.loads(line) for line in execute(root, base).splitlines()]
            output = json.loads(execute(root, base + ["--summary"]))
            expected = {kind: sum(e["type"] == kind for e in events) for kind in ("progress", "text", "complete", "error")}
            if output != expected or output["complete"] != 1:
                raise ValueError("Event summary differs from the replay")
            broken = folder / "partial.sse"
            broken.write_text('data: {"content":"unfinished"}\n\n', encoding="utf-8")
            execute(root, base + ["--summary", str(broken)], 1)
            return "node replay.mjs --summary", output

        if repo == "companyai-document-intelligence":
            execute(root, [py, "-m", "unittest", "discover", "-s", "tests", "-v"])
            execute(root, ["node", "--test", "grounding/ground-profit-loss.test.cjs"])
            execute(root, [py, "examples/make_case.py", temp])
            base = [py, "-m", "companyai_demo", "--financials", str(folder / "financials.xlsx")]
            clean = base.copy()
            base += ["--board", str(folder / "board.docx"), "--auditor", str(folder / "auditor.docx")]
            command = ("python examples/make_case.py examples/generated\n"
                       "python -m companyai_demo --financials examples/generated/financials.xlsx "
                       "--board examples/generated/board.docx --auditor examples/generated/auditor.docx")
        elif repo == "retrieval-eval-lab":
            execute(root, [py, "-m", "unittest", "-v"])
            base = [py, "evaluate.py", "example.json", "--k", "3"]
            data = json.loads((root / "example.json").read_text(encoding="utf-8"))
            data["candidate"] = data["baseline"]
            path = folder / "identical.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            clean = [py, "evaluate.py", str(path), "--k", "3"]
            command = "python evaluate.py example.json --k 3"
        elif repo == "llm-usage-audit":
            execute(root, [py, "-m", "unittest", "-v"])
            base = [py, "audit.py", "events.example.jsonl", "rates.example.json"]
            path = folder / "one.jsonl"
            path.write_text((root / "events.example.jsonl").read_text(encoding="utf-8").splitlines()[0] + "\n", encoding="utf-8")
            clean = [py, "audit.py", str(path), "rates.example.json"]
            command = "python audit.py events.example.jsonl rates.example.json"
        else:
            raise ValueError(repo)
        output = json.loads(execute(root, base))
        if json.loads(execute(root, base + [feature], 1)) != output:
            raise ValueError("The opt-in failure flag changed the report")
        if json.loads(execute(root, clean + [feature])) != json.loads(execute(root, clean)):
            raise ValueError("Clean case changed with failure flag")
        return command, output
