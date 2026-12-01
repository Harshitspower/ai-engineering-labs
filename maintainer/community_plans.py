"""Infer a small tabular program from a public worked request and verify its numerical output."""
import gzip
import html
import json
import math
import re
import sqlite3
from datetime import date
from urllib.parse import urlencode

from public_sources import read

FIELD = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,31}\Z")
PRE = re.compile(r"<pre[^>]*>\s*<code[^>]*>(.*?)</code>\s*</pre>", re.I | re.S)
OPS = {"sum": ("SUM", "sum|total"), "mean": ("AVG", "mean|average"),
       "min": ("MIN", "min|minimum"), "max": ("MAX", "max|maximum"),
       "count": ("COUNT", "count|size"), "distinct": ("COUNT", "unique|distinct")}


def parse_table(block):
    lines = html.unescape(re.sub("<[^>]+>", "", block)).strip().splitlines()
    if not 3 <= len(lines) <= 90:
        return []
    cols = lines[0].split()
    if not 2 <= len(cols) <= 12 or len({c.lower() for c in cols}) != len(cols) or not all(FIELD.fullmatch(c) for c in cols):
        return []
    rows = []
    for line in lines[1:]:
        fields = line.split()
        if len(fields) == len(cols) + 1 and fields[0].isdigit():
            fields = fields[1:]
        if len(fields) != len(cols) or any(not re.fullmatch(r"[\w.:-]{1,50}", v) or v in {"...", "NaN", "None"} for v in fields):
            return []
        rows.append(dict(zip(cols, fields)))
    return rows


def number(v):
    try:
        value = float(v)
        return value if math.isfinite(value) else None
    except (ValueError, TypeError):
        return None


def oracle(rows, plan):
    # Identifiers are quoted, while every public example value is passed as a bound parameter.
    quote = lambda name: '"' + name.replace('"', '""') + '"'
    cols = list(rows[0])
    groups = plan["groups"]
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE sample (" + ", ".join(quote(c) for c in cols) + ")")
        db.executemany("INSERT INTO sample VALUES (" + ",".join("?" for _ in cols) + ")",
                       ([row[c] if c in groups else number(row[c]) for c in cols] for row in rows))
        aggs = [OPS[m["op"]][0] + "(" + ("DISTINCT " if m["op"] == "distinct" else "") + quote(m["field"]) + ")"
                for m in plan["measures"]]
        by = ", ".join(map(quote, groups))
        query = "SELECT " + by + ", " + ", ".join(aggs) + " FROM sample GROUP BY " + by + " ORDER BY " + by
        return [dict(zip([*groups, *(m["out"] for m in plan["measures"])], record)) for record in db.execute(query)]


def infer(rows, expected, description):
    if not rows or not expected or len(rows) <= len(expected) or len(expected) < 2:
        return None
    groups = [f for f in expected[0] if any(number(r[f]) is None for r in expected)]
    if not 1 <= len(groups) <= 3 or any(g not in rows[0] for g in groups):
        return None
    outputs = [c for c in expected[0] if c not in groups]
    if not outputs or len(outputs) > 5:
        return None
    ordered = sorted(expected, key=lambda row: tuple(row[g] for g in groups))
    plan = {"groups": groups, "measures": []}
    for col in outputs:
        choices = []
        # Require a real named input measure for each output.
        for field in rows[0]:
            if field in groups or (col in rows[0] and col != field) or any(number(r[field]) is None for r in rows):
                continue
            for op, (_, words) in OPS.items():
                measure = {"field": field, "op": op, "out": col}
                scored = oracle(rows, {"groups": groups, "measures": [measure]})
                if len(scored) != len(ordered) or not all(
                    all(a[g] == b[g] for g in groups) and math.isclose(a[col], float(b[col]), rel_tol=1e-8, abs_tol=1e-8)
                    for a, b in zip(scored, ordered)
                ):
                    continue
                explicit = bool(re.search(r"\b(?:" + words + r")\s+(?:of\s+)?`?" + re.escape(field.lower()) + r"\b", description))
                choices.append((explicit, measure))
        positive = [m for explicit, m in choices if explicit] or [m for _, m in choices]
        if len(positive) != 1:
            return None
        plan["measures"].append(positive[0])
    return plan


def from_question(item):
    if len(item.get("body", "")) > 24000 or item.get("score", 0) < 1 or not item.get("is_answered"):
        return None
    body = item["body"]
    marker = re.search(r"(?:expected|desired)\s+(?:output|result)", body, re.I)
    if not marker:
        return None
    before = [parse_table(m[1]) for m in PRE.finditer(body[:marker.start()])]
    after = [parse_table(m[1]) for m in PRE.finditer(body[marker.end():])]
    before, after = [r for r in before if r], [r for r in after if r]
    if len(before) != 1 or len(after) != 1:
        return None
    desc = html.unescape(re.sub("<[^>]+>", "", PRE.sub(" ", body))).casefold()
    plan = infer(before[0], after[0], desc)
    if not plan:
        return None
    license_name = item.get("content_license", "")
    if license_name not in {"CC BY-SA 3.0", "CC BY-SA 4.0"} or type(item.get("question_id")) is not int:
        return None
    groups, measures = plan["groups"], plan["measures"]
    # Canonicalize the operations independent of the source's choice of column names.
    ops = sorted(m["op"] for m in measures)
    fingerprint = "group-report-" + str(len(groups)) + "-" + "-".join(ops)
    slug = fingerprint + "-builder"
    cols = list(dict.fromkeys(m["field"] for m in measures))
    fixtures = []
    for i in range(4):
        row = {k: f"group-{i // 2 + 1}-{j + 1}" for j, k in enumerate(groups)}
        row.update({k: (i + j + 1) * 3 for j, k in enumerate(cols)})
        fixtures.append(row)
    summary = ", ".join(m["op"] + "(" + m["field"] + ")" for m in measures)
    cases = [{"input": {"rows": r}, "output": oracle(r, plan) if r else []} for r in (fixtures, fixtures[::-1], fixtures[:1], [])]
    return {"slug": slug, "fingerprint": fingerprint, "family": "community", "kind": "client", "method": "cohort_report",
            "title": "Grouped " + " and ".join(dict.fromkeys(op.title() for op in ops)) + " Report",
            "source": "https://stackoverflow.com/q/" + str(item["question_id"]), "contract": plan,
            "purpose": f"Turn observation rows into a report grouped by {', '.join(groups)}. Compute {summary} in one pass over the groups.",
            "usage": "Supply the grouping and measure columns shown above. An optional columns mapping in the settings file maps the published column names to your own input headings.",
            "limits": f"The inferred plan matched all {len(after[0])} expected groups in the source's {len(before[0])}-row example. "
                      "Values must be finite numbers and group identifiers must be text. The bundled example uses synthetic records.",
            "credit": re.sub(r"[^\w .-]", "", html.unescape(item.get("owner", {}).get("display_name", "")))[:80] or "Stack Overflow contributor",
            "source_license": license_name, "cases": cases, "invalid": [{"rows": [{}]}, {"rows": [dict(fixtures[0], **{cols[0]: "bad"})]}]}


def community_candidates(excluded, history):
    known = {s["fingerprint"] for s in history}
    searches = [("group", "votes", 1), ("aggregate", "activity", 1)]
    if any(s.get("family") == "community" for s in history):
        searches.insert(0, ("group", "votes", 2 + date.today().toordinal() % 12))
    for title, sort, page in searches:
        query = urlencode({"site": "stackoverflow", "tagged": "pandas", "title": title, "body": "expected output",
                           "sort": sort, "page": page, "pagesize": 65, "filter": "withbody"})
        raw = read("https://api.stackexchange.com/2.3/search/advanced?" + query, 1800000)
        if raw.startswith(b"\x1f\x8b"):
            raw = gzip.decompress(raw)
        result = json.loads(raw)
        for question in result["items"]:
            spec = from_question(question)
            if spec and spec["slug"] not in excluded and spec["fingerprint"] not in known:
                yield spec
        if result.get("backoff") or result.get("quota_remaining", 0) < 2:
            break
