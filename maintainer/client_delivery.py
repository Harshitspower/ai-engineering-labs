"""Check actual exported files before allowing a client project to publish."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def verify_exports(folder, spec):
    case = spec["cases"][0]
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)
        src = dest / "client.jsonl"
        opts = dest / "options.json"
        src.write_text("".join(json.dumps(r) + "\n" for r in case["input"]["rows"]), encoding="utf-8")
        opts.write_text(json.dumps({k: v for k, v in case["input"].items() if k != "rows"}), encoding="utf-8")
        out = dest / "results.jsonl"
        cmd = [sys.executable, "app.py", str(src), "--options", str(opts), "--output", str(out)]
        subprocess.run(cmd, cwd=folder, check=True, timeout=30)
        records = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
        if records != case["output"]:
            raise ValueError("Exported JSONL differs from reference rows")
        prior = out.read_bytes()
        if subprocess.run(cmd, cwd=folder, capture_output=True, timeout=30).returncode == 0 or out.read_bytes() != prior:
            raise ValueError("Existing output was not preserved")
        path = dest / "results.csv"
        subprocess.run([sys.executable, "app.py", "example.json", "--output", str(path)], cwd=folder, check=True, timeout=30)
        with path.open(encoding="utf-8", newline="") as handle:
            table = list(csv.DictReader(handle))
        if len(table) != len(records) or (records and set(table[0]) != {k for row in records for k in row}):
            raise ValueError("Exported CSV differs from reference shape")
        for actual, expected in zip(table, records):
            for field, cell in actual.items():
                value = expected.get(field)
                if isinstance(value, (list, dict)):
                    equal = json.loads(cell) == value
                elif isinstance(value, str) and (value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n"))):
                    equal = cell == "'" + value
                else:
                    equal = cell == ("" if value is None else str(value))
                if not equal:
                    raise ValueError(f"Exported CSV value differs in {field}")
        # Run the same public entry point on a client-style CSV file as well.
        if spec["method"] != "dataset_export":
            rows = case["input"]["rows"]
            csv_input = dest / "client.csv"
            with csv_input.open("w", newline="", encoding="utf-8") as handle:
                tab = csv.DictWriter(handle, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
                tab.writeheader()
                tab.writerows(rows)
            csv_output = dest / "scored.json"
            subprocess.run([sys.executable, "app.py", str(csv_input), "--options", str(opts), "--output", str(csv_output)], cwd=folder, check=True, timeout=30)
            parsed = json.loads(csv_output.read_text(encoding="utf-8"))
            field = (spec["contract"]["measures"][0]["out"] if spec["method"] == "cohort_report"
                     else {"batch_predict": "prediction", "rank_fusion": "score", "training_split": "split"}[spec["method"]])
            if [r[field] for r in parsed] != [r[field] for r in records]:
                raise ValueError("CSV input produced different decisions")


def client_readme(spec, output):
    lines = [f"# {spec['title']}", "", spec["purpose"], "", "## Use with your data", "", spec["usage"], "",
             "Run with Python 3.10 or newer. The application works offline using the standard library.", "",
             "```sh", "python app.py example.json --output example-results.csv",
             "python app.py client.jsonl --output results.jsonl", "python -m unittest -v", "```", "",
             "CSV, JSONL and JSON inputs are supported. Use a new output path for each run. "
             "Add `--options settings.json` to pass a JSON object of settings. "
             "CSV prefixes formula-like text with an apostrophe for spreadsheet use. JSON and JSONL preserve the original text.", ""]
    if "fields" in spec:
        lines += ["## Input columns", "", "| Column | Meaning | Source unit |", "| --- | --- | --- |"]
        for field, desc, unit in spec["fields"]:
            cells = [str(v).replace("|", "\\|").replace("\n", " ") for v in (field, desc, unit or "Unspecified")]
            lines.append("| " + " | ".join(cells) + " |")
        lines.append("")
    lines += ["## Worked result", "", "```json", output.strip(), "```", "", spec["limits"], ""]
    if "benchmark" in spec:
        lines += [f"{spec['attribution']} created the dataset used to fit this model and generate its examples. "
                  f"[Dataset record]({spec['source']}) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).", "",
                  "The source record in this folder includes the CSV checksum, split sizes and both errors. "
                  "Reproduce the fit with the repository's maintainer/engineering_data.py train function on the recorded CSV, "
                  "using the listed feature order and target.", ""]
    elif "source_license" in spec:
        version = spec["source_license"].split()[-1]
        lines += [f"The transformation plan is adapted from a worked example by {spec['credit']}. "
                  f"[Original question]({spec['source']}) · [Adapted plan and example license, {spec['source_license']}](https://creativecommons.org/licenses/by-sa/{version}/)."]
    else:
        lines += ["## Reported problem", "",
                  "This standalone workflow addresses the data-processing need reported in these public issues. "
                  "It runs on files exported by the client.", ""]
        for url in spec["evidence"]:
            repo, number = url.removeprefix("https://github.com/").split("/issues/")
            lines.append(f"- [{repo} #{number}]({url})")
    return "\n".join(lines).rstrip() + "\n"
