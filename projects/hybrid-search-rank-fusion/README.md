# Hybrid Search Rank Fusion

Merge ranked results from several retrievers into one deterministic result list for each query.

## Use with your data

Provide query, source, document and rank (starting at 1). An optional namespace distinguishes documents with identical IDs. Use a JSON options file to set k (default 60) and positive weights by source. Each source contributes weight / (k + rank).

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
    "query": "delivery",
    "rank": 1,
    "document": "B",
    "namespace": "",
    "score": 0.833333333333
  },
  {
    "query": "delivery",
    "rank": 2,
    "document": "A",
    "namespace": "",
    "score": 0.5
  }
]
```

Duplicate hits from one source count once at their best rank. Ties are resolved by namespace and document ID.

## Reported problem

This standalone workflow addresses the data-processing need reported in these public issues. It runs on files exported by the client.

- [qdrant/qdrant #6963](https://github.com/qdrant/qdrant/issues/6963)
- [deepset-ai/haystack #5551](https://github.com/deepset-ai/haystack/issues/5551)
- [deepset-ai/haystack #6617](https://github.com/deepset-ai/haystack/issues/6617)
