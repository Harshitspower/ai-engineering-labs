def evaluate(case):
    """Aggregate one integer field from an input record set."""
    records = case["records"]
    if not isinstance(records, list) or not records:
        raise ValueError("records must be a non-empty array")
    values = [row[FIELD] for row in records]
    if any(type(value) is not int for value in values):
        raise ValueError("all field values must be integers")
    return {"result": AGGREGATE(values)}
