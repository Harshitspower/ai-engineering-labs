# Energy Efficiency Batch Estimator

Estimate Heating Load for a batch of observations and export a scored table.

## Use with your data

Supply one row per observation using the source columns below. The output keeps the input columns, adds prediction and lists features outside the training range. Predictions use the target's original unit.

Run with Python 3.10 or newer. The application works offline using the standard library.

```sh
python app.py example.json --output example-results.csv
python app.py client.jsonl --output results.jsonl
python -m unittest -v
```

CSV, JSONL and JSON inputs are supported. Use a new output path for each run. Add `--options settings.json` to pass a JSON object of settings. CSV prefixes formula-like text with an apostrophe for spreadsheet use. JSON and JSONL preserve the original text.

## Input columns

| Column | Meaning | Source unit |
| --- | --- | --- |
| X1 | Relative Compactness | Unspecified |
| X2 | Surface Area | Unspecified |
| X3 | Wall Area | Unspecified |
| X4 | Roof Area | Unspecified |
| X5 | Overall Height | Unspecified |
| X6 | Orientation | Unspecified |
| X7 | Glazing Area | Unspecified |
| X8 | Glazing Area Distribution | Unspecified |

## Worked result

```json
[
  {
    "X1": 0.66,
    "X2": 759.5,
    "X3": 318.5,
    "X4": 220.5,
    "X5": 3.5,
    "X6": 4.0,
    "X7": 0.4,
    "X8": 2.0,
    "prediction": 14.684,
    "outside_training_range": []
  }
]
```

On 154 held-out source rows, mean absolute error was 1.145 versus 9.31 for the training median. The first 80% of usable records supplied training candidates. Exact feature vectors present in the last 20% were excluded from training. This single-dataset measurement does not establish performance at a new site.

Athanasios Tsanas, Angeliki Xifara created the dataset used to fit this model and generate its examples. [Dataset record](https://archive.ics.uci.edu/dataset/242/energy+efficiency) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The source record in this folder includes the CSV checksum, split sizes and both errors. Reproduce the fit with the repository's maintainer/engineering_data.py train function on the recorded CSV, using the listed feature order and target.
