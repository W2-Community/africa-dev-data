"""
Reads the registry: the migration files under migrations/.

The format is Electric Capital's open-dev-data migration format, so an
accepted file can be sent upstream unchanged:

    -- community: web3bridge          (optional header, our addition; EC ignores it)
    repadd Stellar https://github.com/org/repo #protocol
    repadd "BNB Chain" https://github.com/org/repo
    reprem Stellar https://github.com/org/repo      (removes a repo from an ecosystem)

Rules taken from EC's parser (src/open_dev_data/taxonomy.py):
  - a line whose first non-space character is "#" is a comment
  - the keyword is the first six characters; anything else is ignored, which
    is why "-- ..." comment lines are safe in EC's tool
  - tokens split on whitespace; single or double quotes group a token
  - repadd takes an ecosystem, a URL and optional tags; reprem takes two

Standard library only, so it runs in CI and inside the dashboard pipeline.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UNCLASSIFIED = "Unclassified"

# Commands a contributor may use. ecoadd/ecocon/ecodis/ecorem/ecomov/repmov are
# Electric Capital keywords that change the taxonomy itself: maintainers only.
CONTRIBUTOR_KEYWORDS = {"repadd", "reprem"}
MAINTAINER_KEYWORDS = {"ecoadd", "ecocon", "ecodis", "ecorem", "ecomov", "repmov"}
ALL_KEYWORDS = CONTRIBUTOR_KEYWORDS | MAINTAINER_KEYWORDS

FILENAME = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{6})_([a-z0-9][a-z0-9_-]{0,63})$")
TAG = re.compile(r"^#[a-z0-9][a-z0-9-]{0,39}$")
COMMUNITY = re.compile(r"^--\s*community:\s*([a-z0-9][a-z0-9-]{0,39})\s*$", re.I)
GITHUB_URL = re.compile(r"^https?://(?:www\.)?github\.com/([A-Za-z0-9-]{1,39})/([A-Za-z0-9._-]{1,100}?)(?:\.git)?/?$")


class ParseError(ValueError):
    pass


def split(line: str) -> list[str]:
    """EC's tokeniser: whitespace-separated, quotes group and are removed."""
    tokens, i, n = [], 0, len(line)
    while i < n:
        while i < n and line[i].isspace():
            i += 1
        if i >= n:
            break
        if line[i] in "\"'":
            quote = line[i]
            i += 1
            start = i
            while i < n and line[i] != quote:
                i += 1
            if i >= n:
                raise ParseError("unterminated quote")
            tokens.append(line[start:i])
            i += 1
        else:
            start = i
            while i < n and not line[i].isspace():
                i += 1
            tokens.append(line[start:i])
    return tokens


def normalise_url(url: str) -> tuple[str, str, str]:
    """Returns (canonical URL, owner, repo). Raises ParseError if it is not a GitHub repository URL."""
    m = GITHUB_URL.match(url.strip())
    if not m:
        raise ParseError(f"not a GitHub repository URL: {url}")
    owner, repo = m.group(1), m.group(2)
    if repo in {".", ".."}:
        raise ParseError(f"not a GitHub repository URL: {url}")
    return f"https://github.com/{owner}/{repo}", owner, repo


def quote(name: str) -> str:
    return f'"{name}"' if re.search(r"\s", name) else name


@dataclass
class Command:
    keyword: str
    args: list[str]
    tags: list[str]
    line_no: int
    url: str | None = None  # canonical, for repadd/reprem
    owner: str | None = None


@dataclass
class Migration:
    path: Path
    timestamp: str
    slug: str
    community: str | None
    commands: list[Command] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def parse_file(path: Path) -> Migration:
    m = FILENAME.match(path.name)
    mig = Migration(path=path, timestamp=m.group(1) if m else "", slug=m.group(2) if m else "", community=None)
    if not m:
        mig.errors.append(f"{path.name}: the file name must be YYYY-MM-DDThhmmss_<name> (lowercase letters, digits, - or _)")
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        mig.errors.append(f"{path.name}: not UTF-8 text")
        return mig
    for no, raw in enumerate(text.split("\n"), start=1):
        line = raw.rstrip("\r")
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("--"):
            c = COMMUNITY.match(stripped)
            if c:
                if mig.community and mig.community != c.group(1).lower():
                    mig.errors.append(f"{path.name}:{no}: more than one community header")
                mig.community = c.group(1).lower()
            continue
        keyword = line[0:6]
        if keyword not in ALL_KEYWORDS:
            mig.errors.append(f"{path.name}:{no}: unknown command '{line[:20]}' (use repadd, reprem, or start a comment with --)")
            continue
        try:
            tokens = split(line[6:])
        except ParseError as e:
            mig.errors.append(f"{path.name}:{no}: {e}")
            continue
        cmd = Command(keyword=keyword, args=tokens, tags=[], line_no=no)
        if keyword == "repadd":
            if len(tokens) < 2:
                mig.errors.append(f"{path.name}:{no}: repadd needs an ecosystem and a repository URL")
                continue
            cmd.args, cmd.tags = tokens[:2], tokens[2:]
            bad = [t for t in cmd.tags if not TAG.match(t)]
            if bad:
                mig.errors.append(f"{path.name}:{no}: tags look like #protocol (lowercase, digits, -): {' '.join(bad)}")
        elif keyword == "reprem" and len(tokens) != 2:
            mig.errors.append(f"{path.name}:{no}: reprem needs exactly an ecosystem and a repository URL")
            continue
        if keyword in {"repadd", "reprem"}:
            try:
                cmd.url, cmd.owner, _ = normalise_url(cmd.args[1])
            except ParseError as e:
                mig.errors.append(f"{path.name}:{no}: {e}")
                continue
        mig.commands.append(cmd)
    return mig


def load_lines(path: Path) -> set[str]:
    if not path.exists():
        return set()
    return {l.strip() for l in path.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")}


def ecosystems(root: Path = ROOT) -> set[str]:
    return load_lines(root / "ecosystems.txt") | {UNCLASSIFIED}


def communities(root: Path = ROOT) -> set[str]:
    return {c.lower() for c in load_lines(root / "communities.txt")}


def maintainers(root: Path = ROOT) -> set[str]:
    return {m.lower().lstrip("@") for m in load_lines(root / "MAINTAINERS")}


def migration_files(directory: Path) -> list[Path]:
    return sorted((p for p in directory.iterdir() if p.is_file() and not p.name.startswith(".")), key=lambda p: p.name)


@dataclass
class State:
    """The registry after applying every migration in order: (ecosystem, url) -> details."""
    pairs: dict[tuple[str, str], dict] = field(default_factory=dict)

    def apply(self, mig: Migration) -> list[str]:
        problems = []
        for c in mig.commands:
            if c.keyword == "repadd":
                key = (c.args[0], c.url.lower())
                if key in self.pairs:
                    problems.append(f"{mig.path.name}:{c.line_no}: {c.url} is already in {c.args[0]}")
                    continue
                self.pairs[key] = {"ecosystem": c.args[0], "url": c.url, "tags": c.tags, "community": mig.community, "added_in": mig.path.name}
            elif c.keyword == "reprem":
                key = (c.args[0], c.url.lower())
                if key not in self.pairs:
                    problems.append(f"{mig.path.name}:{c.line_no}: {c.url} is not in {c.args[0]}, so it cannot be removed")
                    continue
                del self.pairs[key]
        return problems

    def repos(self) -> list[dict]:
        return sorted(self.pairs.values(), key=lambda r: (r["url"].lower(), r["ecosystem"]))


def load_state(directory: Path) -> tuple[State, list[Migration], list[str]]:
    state, migs, problems = State(), [], []
    for p in migration_files(directory):
        mig = parse_file(p)
        migs.append(mig)
        problems += mig.errors
        problems += state.apply(mig)
    return state, migs, problems
