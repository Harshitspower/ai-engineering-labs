"""Read bounded public metadata. Only GitHub's API receives the hosted read token."""
import json
import os
import re
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

NAME = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")
SHA = re.compile(r"[0-9a-f]{40}\Z")
FIELD = re.compile(r"[A-Za-z_][A-Za-z0-9_-]{0,79}\Z")
HF = "huggingface/huggingface.js"
TASK_PATH = re.compile(r"packages/tasks/src/tasks/([a-z0-9-]+)/spec/output\.json\Z")


def read(url, limit=3_000_000):
    headers = {"User-Agent": "ai-engineering-labs", "Accept": "application/json"}
    if url.startswith("https://api.github.com/") and os.getenv("DISCOVERY_READ_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["DISCOVERY_READ_TOKEN"]
    for attempt in range(2):
        try:
            with urlopen(Request(url, headers=headers), timeout=10) as response:
                value = response.read(limit + 1)
            if len(value) > limit:
                raise ValueError("public resource exceeds size limit")
            return value
        except HTTPError as exc:
            if attempt or exc.code not in (429, 502, 503, 504):
                raise
            time.sleep(1)


def inference_sources(excluded):
    tree = json.loads(read(f"https://api.github.com/repos/{HF}/git/trees/main?recursive=1"))
    if tree.get("truncated") or not SHA.fullmatch(tree["sha"]):
        raise ValueError("incomplete inference schema index")
    # Prefer interfaces with nested fields and multiple ways an integration can fail.
    paths = sorted(tree["tree"], key=lambda row: (-row.get("size", 0), row["path"]))
    for entry in paths:
        match = TASK_PATH.fullmatch(entry["path"])
        if not match or not 220 <= entry.get("size", 0) <= 32000:
            continue
        name = match[1]
        if not NAME.fullmatch(name) or name + "-response-check" in excluded:
            continue
        base = f"{HF}/{tree['sha']}/{entry['path']}"
        schema = json.loads(read("https://raw.githubusercontent.com/" + base, 32000))
        yield name, f"https://github.com/{HF}/blob/{tree['sha']}/{entry['path']}", schema


def action_sources(excluded):
    import yaml

    repos = []
    for page in range(1, 5):
        batch = json.loads(read(f"https://api.github.com/orgs/actions/repos?type=public&per_page=100&page={page}", 2000000))
        repos.extend(batch)
        if len(batch) < 100:
            break
    for repo in sorted(repos, key=lambda r: (-r["stargazers_count"], r["name"])):
        name = repo["name"]
        if (repo["archived"] or repo["fork"] or repo["disabled"] or repo.get("is_template") or
                not NAME.fullmatch(name) or name + "-input-preflight" in excluded):
            continue
        api = f"https://api.github.com/repos/actions/{name}"
        try:
            commits = json.loads(read(api + "/commits?path=action.yml&per_page=1", 100000))
        except HTTPError as error:
            if error.code in (404, 409):
                continue
            raise
        if not commits or not SHA.fullmatch(commits[0]["sha"]):
            continue
        sha = commits[0]["sha"]
        try:
            raw = read(f"https://raw.githubusercontent.com/actions/{name}/{sha}/action.yml", 50000)
            meta = yaml.safe_load(raw)
        except HTTPError as error:
            if error.code == 404:
                continue
            raise
        except (ValueError, yaml.YAMLError):
            continue
        if isinstance(meta, dict) and isinstance(meta.get("inputs"), dict):
            yield name, f"https://github.com/actions/{name}/blob/{sha}/action.yml", meta["inputs"]
