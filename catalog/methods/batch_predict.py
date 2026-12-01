import math


def evaluate(case):
    """Estimate a numeric target from the named columns in a batch of observations."""
    rows = case["rows"]
    if not isinstance(rows, list):
        raise ValueError("supply a list of observations")
    result = []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f"expected a record in row {i}")
        if {"prediction", "outside_training_range"} & row.keys():
            raise ValueError("rename existing prediction or outside_training_range columns")
        values, outside = [], []
        for field, bounds in zip(CONTRACT["features"], CONTRACT["ranges"], strict=True):
            raw = row[field]
            if isinstance(raw, bool):
                raise ValueError(f"invalid numeric value for {field} in row {i}")
            x = float(raw)
            if not math.isfinite(x):
                raise ValueError(f"nonfinite input in row {i}")
            values.append(x)
            if not bounds[0] <= x <= bounds[1]:
                outside.append(field)
        node = CONTRACT["tree"]
        while isinstance(node, list):
            column, threshold, left, right = node
            node = left if values[column] <= threshold else right
        result.append(dict(row, prediction=node, outside_training_range=outside))
    return result
