# Grouped Mean and Sum Report

Turn observation rows into a report grouped by Company, Region. Compute mean(Count), sum(Amount) in one pass over the groups.

## Use with your data

Supply the grouping and measure columns shown above. An optional columns mapping in the settings file maps the published column names to your own input headings.

Run with Python 3.10 or newer. The application works offline using the standard library.

```sh
python app.py example.json --output example-results.csv
python app.py client.jsonl --output results.jsonl
python -m unittest -v
```

CSV, JSONL and JSON inputs are supported. Use a new output path for each run. Add `--options settings.json` to pass a JSON object of settings. CSV prefixes formula-like text with an apostrophe for spreadsheet use. JSON and JSONL preserve the original text.

## Worked result

```json
[
  {
    "Company": "group-1-1",
    "Region": "group-1-2",
    "Count": 4.5,
    "Amount": 15.0
  },
  {
    "Company": "group-2-1",
    "Region": "group-2-2",
    "Count": 10.5,
    "Amount": 27.0
  }
]
```

The inferred plan matched all 2 expected groups in the source's 6-row example. Values must be finite numbers and group identifiers must be text. The bundled example uses synthetic records.

The transformation plan is adapted from a worked example by alwaysaskingquestions. [Original question](https://stackoverflow.com/q/50569899) · [Adapted plan and example license, CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
