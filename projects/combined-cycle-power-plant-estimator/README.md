# Combined Cycle Power Plant Batch Estimator

Estimate 420.26-495.76 MW for a batch of observations and export a scored table.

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
| AT | in the range 1.81°C and 37.11°C | C |
| V | in teh range 25.36-81.56 cm Hg | cm Hg |
| AP | in the range 992.89-1033.30 milibar | milibar |
| RH | in the range 25.56% to 100.16% | % |

## Worked result

```json
[
  {
    "AT": 6.45,
    "V": 35.77,
    "AP": 1018.86,
    "RH": 67.84,
    "prediction": 485.07741259,
    "outside_training_range": []
  }
]
```

On 1914 held-out source rows, mean absolute error was 3.551 versus 14.61 for the training median. The first 80% of usable records supplied training candidates. Exact feature vectors present in the last 20% were excluded from training. This single-dataset measurement does not establish performance at a new site.

Pnar Tfekci, Heysem Kaya created the dataset used to fit this model and generate its examples. [Dataset record](https://archive.ics.uci.edu/dataset/294/combined+cycle+power+plant) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The source record in this folder includes the CSV checksum, split sizes and both errors. Reproduce the fit with the repository's maintainer/engineering_data.py train function on the recorded CSV, using the listed feature order and target.
