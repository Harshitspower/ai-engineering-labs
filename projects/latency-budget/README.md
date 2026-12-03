# Latency Budget

Find the median, p95 and number of requests over an explicit response-time budget.

## Run

```sh
python app.py example.json
python -m unittest -v
```

## Worked example

```json
{
  "samples": 5,
  "budget_ms": 1000,
  "p50_ms": 800,
  "p95_ms": 5000,
  "above_budget": 1
}
```

The input represents completed requests from one comparable workload. Include disconnects separately when measuring reliability.
