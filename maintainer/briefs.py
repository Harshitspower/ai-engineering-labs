"""Turn an owner's numeric input/output examples into a small, testable metrics CLI."""
import json
import re
from urllib.request import Request, urlopen
from urllib.error import URLError

OWNER_ID = 145926267
OPS = {"sum": sum, "min": min, "max": max, "count": len}
URL = "https://api.github.com/repos/Harshitspower/ai-engineering-labs/issues?creator=Harshitspower&state=open&sort=created&direction=asc&per_page=100"


def spec_from_issue(issue):
    title = issue.get("title", "")
    prefix = "Lab brief: "
    if issue.get("user", {}).get("id") != OWNER_ID or "pull_request" in issue or not title.startswith(prefix):
        return None
    slug = title[len(prefix):]
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", slug) or len(slug) > 55:
        raise ValueError("use a short lowercase project slug")
    raw = issue.get("body") or ""
    block = re.search(r"^```json\s*\n(.*?)\n```", raw, re.M | re.S)
    if not block or len(block[1]) > 12000:
        raise ValueError("a JSON example block is required")
    value = json.loads(block[1])
    field, cases = value["field"], value["cases"]
    if not isinstance(field, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,39}", field):
        raise ValueError("invalid field name")
    if not isinstance(cases, list) or not 3 <= len(cases) <= 12:
        raise ValueError("supply 3 to 12 examples")
    candidates = set(OPS)
    vectors = []
    for case in cases:
        values, expected = case["values"], case["expected"]
        if (not isinstance(values, list) or not 1 <= len(values) <= 32 or
                any(type(n) is not int or abs(n) > 10**9 for n in values) or type(expected) is not int):
            raise ValueError("supply bounded integer lists and integer answers")
        candidates &= {name for name, fn in OPS.items() if fn(values) == expected}
        vectors.append({"input": {"records": [{field: n} for n in values]}, "output": {"result": expected}})
    if len(candidates) != 1 or len({tuple(c["values"]) for c in cases}) < 3:
        raise ValueError("examples must uniquely identify one supported metric")
    op = candidates.pop()
    return {"slug": slug, "title": slug.replace("-", " ").title(),
            "purpose": f"Calculate the {op} of the integer field `{field}` across supplied records.",
            "limits": "All records must use the same integer unit. Inputs with missing fields require correction.",
            "method": "metric", "field": field, "operation": op, "issue": issue["number"],
            "cases": vectors, "invalid": [{"records": []}, {"records": [{}]}, {"records": [{field: True}]}]}


def next_brief(excluded):
    for page in range(1, 6):
        request = Request(f"{URL}&page={page}", headers={"Accept": "application/vnd.github+json", "User-Agent": "portfolio-labs"})
        try:
            with urlopen(request, timeout=12) as response:
                issues = json.load(response)
        except (URLError, TimeoutError) as error:
            print(f"Optional owner briefs unavailable: {error}")
            return None
        for issue in issues:
            try:
                spec = spec_from_issue(issue)
            except (ValueError, KeyError, TypeError) as error:
                print(f"Skipping lab brief #{issue['number']}: {error}")
                continue
            if spec and spec["slug"] not in excluded:
                return spec
        if len(issues) < 100:
            break
    return None
