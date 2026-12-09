# Grouped Stratified Training Split

Build a labeled train/test manifest while keeping repeated records from the same group together.

## Use with your data

Provide id and label columns. To keep all pages of a document together, set group_column to the document ID field. Options include label_column, group_column, seed and test_fraction. Filter the resulting split column to obtain each partition.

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
    "id": "a",
    "label": "yes",
    "split": "test"
  },
  {
    "id": "b",
    "label": "yes",
    "split": "train"
  },
  {
    "id": "c",
    "label": "rare",
    "split": "train"
  },
  {
    "id": "a",
    "label": "yes",
    "page": 2,
    "split": "test"
  }
]
```

Allocations use group counts within each label. Single-group labels stay in training. A group with conflicting labels requires correction.

## Reported problem

This standalone workflow addresses the data-processing need reported in these public issues. It runs on files exported by the client.

- [argilla-io/argilla #3116](https://github.com/argilla-io/argilla/issues/3116)
- [argilla-io/argilla #3102](https://github.com/argilla-io/argilla/issues/3102)
