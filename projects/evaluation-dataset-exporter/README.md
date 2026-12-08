# Evaluation Dataset Exporter

Convert evaluation dataset records into portable CSV, JSONL or JSON files while retaining nested examples and Unicode.

## Use with your data

Read a JSON array, an exported API page with a data array, CSV, or JSONL. Use a JSON options file with a columns list to select fields. JSONL preserves nested objects, nulls and lists. CSV represents nested values as JSON text.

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
    "id": "007",
    "input": {
      "question": "\u0915\u092c?"
    },
    "expectedOutput": "\u0906\u091c",
    "literal": "=1+2"
  },
  {
    "id": "008",
    "input": [
      "one",
      "two"
    ],
    "metadata": {
      "version": 2
    }
  }
]
```

Supply the downloaded records or each exported page. The tool works offline and reads only the file you select.

## Reported problem

This standalone workflow addresses the data-processing need reported in these public issues. It runs on files exported by the client.

- [langfuse/langfuse #6090](https://github.com/langfuse/langfuse/issues/6090)
