# Citation Coverage

Audit whether the citations attached to each claim resolve to known evidence IDs.

## Run

```sh
python app.py example.json
python -m unittest -v
```

## Worked example

```json
{
  "claims": [
    {
      "claim": "profit",
      "status": "linked",
      "unknown": []
    },
    {
      "claim": "tax",
      "status": "unknown_source",
      "unknown": [
        "X"
      ]
    },
    {
      "claim": "date",
      "status": "unreferenced",
      "unknown": []
    }
  ],
  "linked": 1,
  "total": 3
}
```

A resolved ID proves that the source exists in the supplied registry. A reviewer must still judge whether its content supports the claim.
