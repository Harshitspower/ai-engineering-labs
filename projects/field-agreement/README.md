# Field Agreement

Score structured extraction against a labeled document and separate omissions, wrong values and unexpected fields.

## Run

```sh
python app.py example.json
python -m unittest -v
```

## Worked example

```json
{
  "matched": [
    "profit"
  ],
  "wrong": [
    "cin"
  ],
  "missing": [
    "tax"
  ],
  "extra": [
    "other"
  ]
}
```

Inputs must already use matching periods, units and field identifiers. Exact string equality deliberately preserves leading zeros.
