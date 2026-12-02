"""
GitHub lookups for the validator and the scanner: GraphQL in batches, so a
pull request listing 300 repositories costs a handful of requests.

Reads a token from GITHUB_TOKEN (CI provides one), or from `gh auth token`.
Standard library only.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.error
import urllib.request

import signals

API = "https://api.github.com/graphql"
BATCH = 20

# Files read from the default branch to recognise crypto code. Kept small: each is one GraphQL field.
FILES = {
    "pkg": "package.json",
    "cargo": "Cargo.toml",
    "gomod": "go.mod",
    "req": "requirements.txt",
    "pyproject": "pyproject.toml",
    "foundry": "foundry.toml",
    "hardhatJs": "hardhat.config.js",
    "hardhatTs": "hardhat.config.ts",
    "anchor": "Anchor.toml",
    "move": "Move.toml",
    "scarb": "Scarb.toml",
    "nargo": "Nargo.toml",
}

REPO_FIELDS = """
  nameWithOwner url isPrivate isFork isArchived createdAt pushedAt description
  owner { __typename login }
  primaryLanguage { name }
  languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { nodes { name } }
  repositoryTopics(first: 20) { nodes { topic { name } } }
  defaultBranchRef { target { ... on Commit { history { totalCount } } } }
  tree: object(expression: "HEAD:") { ... on Tree { entries { name type } } }
""" + "\n".join(f'  {alias}: object(expression: "HEAD:{path}") {{ ... on Blob {{ text }} }}' for alias, path in FILES.items())

# Monorepos keep their manifests one level down (contracts/, packages/, frontend/...).
# Repositories with no signal at the root get a second look in up to this many folders.
SUBDIRS = 8
SKIP_DIRS = {"docs", "doc", "test", "tests", "scripts", "assets", "images", "public", "static", "examples", "node_modules", "vendor", "target", "dist", "build"}
DEEP_FILES = ["package.json", "Cargo.toml", "go.mod", "foundry.toml", "hardhat.config.ts", "hardhat.config.js", "Anchor.toml", "Move.toml", "Scarb.toml"]


def token() -> str:
    t = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if t:
        return t
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        raise SystemExit("No GitHub token: set GITHUB_TOKEN, or log in with `gh auth login`.")


def graphql(query: str, variables: dict | None = None, tok: str | None = None) -> dict:
    body = json.dumps({"query": query, "variables": variables or {}}).encode()
    for attempt in range(5):
        req = urllib.request.Request(API, data=body, headers={
            "Authorization": f"bearer {tok or token()}",
            "Content-Type": "application/json",
            "User-Agent": "africa-dev-data-validator",
        })
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                out = json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (502, 503, 504) or (e.code == 403 and attempt < 4):
                time.sleep(2 ** attempt * 3)
                continue
            raise
        except urllib.error.URLError:
            time.sleep(2 ** attempt * 3)
            continue
        # NOT_FOUND errors are expected (missing or private repositories): the field is null.
        errs = [e for e in out.get("errors", []) if e.get("type") != "NOT_FOUND"]
        if errs and not out.get("data"):
            raise RuntimeError(f"GitHub GraphQL error: {errs[0].get('message')}")
        return out.get("data") or {}
    raise RuntimeError("GitHub did not answer after 5 attempts")


def lookup(repos: list[tuple[str, str]], tok: str | None = None) -> dict[str, dict | None]:
    """(owner, name) pairs -> repository facts keyed by 'owner/name' lowercased; None if missing or private."""
    out: dict[str, dict | None] = {}
    for i in range(0, len(repos), BATCH):
        chunk = repos[i:i + BATCH]
        parts = [f'r{j}: repository(owner: {json.dumps(o)}, name: {json.dumps(n)}) {{ {REPO_FIELDS} }}' for j, (o, n) in enumerate(chunk)]
        data = graphql("query {\n" + "\n".join(parts) + "\n}", tok=tok)
        for j, (o, n) in enumerate(chunk):
            node = data.get(f"r{j}")
            out[f"{o}/{n}".lower()] = raw(node) if node else None
    finish([v for v in out.values() if v], tok)
    return out


def raw(node: dict) -> dict:
    """Repository facts before the crypto signals are computed (finish() adds them)."""
    files = {FILES[a]: (node.get(a) or {}).get("text") for a in FILES if node.get(a)}
    history = (((node.get("defaultBranchRef") or {}).get("target") or {}).get("history") or {}).get("totalCount", 0)
    languages = [l["name"] for l in (node.get("languages") or {}).get("nodes", [])]
    topics = [t["topic"]["name"] for t in (node.get("repositoryTopics") or {}).get("nodes", [])]
    dirs = [e["name"] for e in ((node.get("tree") or {}).get("entries") or [])
            if e["type"] == "tree" and not e["name"].startswith(".") and e["name"].lower() not in SKIP_DIRS][:SUBDIRS]
    return {
        "nameWithOwner": node["nameWithOwner"],
        "url": node["url"],
        "private": node["isPrivate"],
        "fork": node["isFork"],
        "archived": node["isArchived"],
        "createdAt": node["createdAt"],
        "ownerType": node["owner"]["__typename"],
        "ownerLogin": node["owner"]["login"],
        "commits": history,
        "description": node.get("description") or "",
        "_files": files, "_languages": languages, "_topics": topics, "_dirs": dirs,
    }


def finish(items: list[dict], tok: str | None = None) -> None:
    """Computes signals; repositories with no dependency signal at the root get their top folders read too."""
    for f in items:
        found = signals.detect(f["_files"], f["_languages"], f["_topics"])
        f["signals"], f["suggested"] = found["signals"], found["ecosystems"]
    deeper = [f for f in items if f["_dirs"] and not signals.has_dependency_signal(f["signals"])]
    per_query = 4
    for i in range(0, len(deeper), per_query):
        chunk = deeper[i:i + per_query]
        parts = []
        for j, f in enumerate(chunk):
            owner, name = f["nameWithOwner"].split("/", 1)
            fields = " ".join(f'd{k}_{m}: object(expression: {json.dumps("HEAD:" + d + "/" + fn)}) {{ ... on Blob {{ text }} }}'
                              for k, d in enumerate(f["_dirs"]) for m, fn in enumerate(DEEP_FILES))
            parts.append(f'r{j}: repository(owner: {json.dumps(owner)}, name: {json.dumps(name)}) {{ {fields} }}')
        data = graphql("query {\n" + "\n".join(parts) + "\n}", tok=tok)
        for j, f in enumerate(chunk):
            node = data.get(f"r{j}") or {}
            files = dict(f["_files"])
            for k, d in enumerate(f["_dirs"]):
                for m, fn in enumerate(DEEP_FILES):
                    blob = node.get(f"d{k}_{m}")
                    if blob and blob.get("text") is not None:
                        # Merge into the root names: signals only care about the kind of file.
                        key = fn if fn not in files else f"{fn}#{d}"
                        files[key] = blob["text"]
            found = signals.detect(files, f["_languages"], f["_topics"])
            f["signals"], f["suggested"] = found["signals"], found["ecosystems"]
    for f in items:
        for k in ("_files", "_languages", "_topics", "_dirs"):
            f.pop(k, None)


def user_repos(login: str, include_orgs: bool = False, tok: str | None = None) -> list[dict]:
    """Every public, non-fork repository the user owns (and optionally their organisations' repositories), paginated."""
    affiliations = "[OWNER, ORGANIZATION_MEMBER]" if include_orgs else "[OWNER]"
    query = f"""query($login: String!, $after: String) {{
      user(login: $login) {{
        repositories(first: {BATCH}, after: $after, privacy: PUBLIC, isFork: false, ownerAffiliations: {affiliations}, orderBy: {{field: PUSHED_AT, direction: DESC}}) {{
          pageInfo {{ hasNextPage endCursor }}
          nodes {{ {REPO_FIELDS} }}
        }}
      }}
    }}"""
    out, after = [], None
    while True:
        data = graphql(query, {"login": login, "after": after}, tok=tok)
        user = data.get("user")
        if not user:
            raise SystemExit(f"GitHub user not found: {login}")
        page = user["repositories"]
        out += [raw(n) for n in page["nodes"] if n]
        if not page["pageInfo"]["hasNextPage"]:
            finish(out, tok)
            return out
        after = page["pageInfo"]["endCursor"]
