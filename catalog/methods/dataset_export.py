def evaluate(case):
    """Export dataset records, preserving nested values and the order of records."""
    rows = case["rows"]
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("supply a list of dataset records")
    columns = case.get("columns")
    if columns is None:
        return rows
    if (not isinstance(columns, list) or not columns or any(not isinstance(c, str) for c in columns)
            or len(set(columns)) != len(columns)):
        raise ValueError("columns must be a non-empty list of unique field names")
    if rows and set(columns) - set().union(*(row.keys() for row in rows)):
        raise ValueError("requested column never appears in the input")
    return [{name: row.get(name) for name in columns} for row in rows]
