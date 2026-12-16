#!/usr/bin/env python3
"""
Checks the registry, or a pull request against it.

Whole registry, offline (what CI runs on main, and what you can run anytime):

    python tools/validate.py

A pull request (what the GitHub Action runs). The rules, the ecosystem list,
the community list and the maintainer list are read from the BASE branch
checkout, so a pull request cannot change the rules it is checked against:

    python tools/validate.py --base-dir base --head-dir head \
        --diff changed.txt --pr-author <login> [--summary report.md] [--offline]

changed.txt is `git diff --name-status base...head`.

Exit status 0 when there are no errors. Warnings and notes are for the
reviewer and never fail the check.
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import registry  # noqa: E402

MAX_LINES = 500
NEW_REPO_DAYS = 30
FEW_COMMITS = 5


class Report:
    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.notes: list[str] = []
        self.accepted: list[str] = []

    def markdown(self) -> str:
        out = ["## Registry check", ""]
        out.append("**Result: " + ("failed" if self.errors else "passed") + "**")
        for title, items in (("Errors (must be fixed)", self.errors), ("Warnings (a maintainer will look)", self.warnings),
                             ("Notes", self.notes), ("Repositories checked", self.accepted)):
            if items:
                out += ["", f"### {title}", ""] + [f"- {i}" for i in items]
        out.append("")
        return "\n".join(out)


def check_whole(root: Path, report: Report) -> None:
    ecos, comms = registry.ecosystems(root), registry.communities(root)
    state, migs, problems = registry.load_state(root / "migrations")
    report.errors += problems
    for mig in migs:
        if mig.community and mig.community not in comms:
            report.errors.append(f"{mig.path.name}: unknown community '{mig.community}' (see communities.txt)")
    # Ecosystems are checked on what the registry holds now, not on every line ever merged. Migration
    # files never change, so a name Electric Capital renames later must not fail the files that used it.
    for r in state.repos():
        if r["ecosystem"] not in ecos:
            report.errors.append(f"{r['url']} is listed under '{r['ecosystem']}', which is not in ecosystems.txt. If Electric Capital "
                                 f"renamed it, move the repository in a new file: reprem it, then repadd it under the new name.")
    report.notes.append(f"{len(migs)} migration files, {len(state.pairs)} repository-ecosystem entries.")


def parse_diff(text: str) -> list[tuple[str, str]]:
    out = []
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            out.append((parts[0][0], parts[-1]))
    return out


def check_pr(base: Path, head: Path, diff: list[tuple[str, str]], author: str, offline: bool, report: Report) -> None:
    author_l = author.lower()
    maint = registry.maintainers(base)
    is_maintainer = author_l in maint
    ecos, comms = registry.ecosystems(base), registry.communities(base)

    new_files = []
    list_changed = False
    for status, path in diff:
        if path.startswith("migrations/") and status == "A":
            new_files.append(head / path)
        elif path.startswith("migrations/"):
            report.errors.append(f"{path}: existing migration files are history and cannot be changed or deleted. Add a new file instead (reprem removes a repository).")
        elif not is_maintainer:
            report.errors.append(f"{path}: only maintainers change files outside migrations/. Put your submission in one new file under migrations/.")
        elif path == "ecosystems.txt" and status != "D":
            list_changed = True
    if list_changed:
        # A maintainer refreshing the list moves the repositories under renamed names in the same pull
        # request, so its files are checked against the new list. Only a maintainer's change counts.
        ecos = registry.ecosystems(head)
        report.notes.append("This pull request changes ecosystems.txt: its migration files are checked against the new list.")
    if not new_files and not list_changed:
        if not report.errors:
            report.notes.append("No new migration files: nothing to check." + (" (maintainer change)" if is_maintainer else ""))
        return

    state, _, problems = registry.load_state(base / "migrations")
    if problems:
        report.warnings.append(f"The base branch has {len(problems)} existing problems; run tools/validate.py on main.")

    newest = max((p.name[:17] for p in registry.migration_files(base / "migrations")), default="")
    to_lookup: dict[str, tuple[str, str, list]] = {}
    total_lines = 0
    for path in sorted(new_files):
        mig = registry.parse_file(path)
        report.errors += mig.errors
        if mig.timestamp:
            try:
                when = dt.datetime.strptime(mig.timestamp, "%Y-%m-%dT%H%M%S").replace(tzinfo=dt.timezone.utc)
                if when > dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1):
                    report.errors.append(f"{path.name}: the timestamp is in the future; use the current UTC time.")
            except ValueError:
                report.errors.append(f"{path.name}: the timestamp is not a real date and time.")
            if mig.timestamp < newest:
                report.notes.append(f"{path.name}: older than the newest file on main; a maintainer may rename it before merging.")
        if mig.community and mig.community not in comms:
            report.errors.append(f"{path.name}: unknown community '{mig.community}'. Use one from communities.txt, or ask a maintainer to add yours.")
        total_lines += len(mig.commands)
        for c in mig.commands:
            where = f"{path.name}:{c.line_no}"
            if c.keyword in registry.MAINTAINER_KEYWORDS and not is_maintainer:
                report.errors.append(f"{where}: '{c.keyword}' changes the ecosystem list and is for maintainers. Use repadd with an existing ecosystem, or Unclassified.")
                continue
            if c.keyword not in {"repadd", "reprem"}:
                continue
            eco = c.args[0]
            # Only an addition needs a current name. A reprem names what is already listed (State.apply
            # checks that), so a repository under a name Electric Capital has since renamed can still be removed.
            if c.keyword == "repadd" and eco not in ecos:
                report.errors.append(f"{where}: unknown ecosystem '{eco}'. Pick one from ecosystems.txt, or write Unclassified and a maintainer will choose.")
            if c.args[1].rstrip("/") != c.url:
                report.notes.append(f"{where}: URL written as {c.args[1]}, read as {c.url}.")
            owner_repo = c.url.split("github.com/")[1]
            to_lookup.setdefault(owner_repo.lower(), (owner_repo.split("/")[0], owner_repo.split("/")[1], []))[2].append((where, c))
        for p in state.apply(mig):
            report.errors.append(p)

    if list_changed:
        for r in state.repos():
            if r["ecosystem"] not in ecos:
                report.errors.append(f"{r['url']} is listed under '{r['ecosystem']}', which the new ecosystems.txt drops. "
                                     f"Move it in this pull request: reprem it, then repadd it under the new name.")

    if total_lines > MAX_LINES:
        report.errors.append(f"{total_lines} lines in one pull request; the limit is {MAX_LINES}. Split it into several pull requests.")

    if offline:
        report.notes.append("Offline run: repository checks on GitHub were skipped.")
        return

    import github  # noqa: E402  (only needed online)
    found = github.lookup([(o, n) for o, n, _ in to_lookup.values()])
    now = dt.datetime.now(dt.timezone.utc)
    for key, (o, n, uses) in to_lookup.items():
        f = found.get(key)
        for where, c in uses:
            if f is None:
                report.errors.append(f"{where}: {c.url} was not found, or is private. Only public repositories can be listed.")
                continue
            if f["nameWithOwner"].lower() != key:
                report.errors.append(f"{where}: {c.url} has moved to https://github.com/{f['nameWithOwner']}. Use the current URL.")
                continue
            owner_is_user = f["ownerType"] == "User"
            if c.keyword == "reprem":
                if owner_is_user and f["ownerLogin"].lower() != author_l and not is_maintainer:
                    report.errors.append(f"{where}: only the owner ({f['ownerLogin']}) or a maintainer can remove this personal repository.")
                elif not owner_is_user:
                    report.warnings.append(f"{where}: removing an organisation's repository; a maintainer will confirm with the organisation.")
                continue
            if f["private"]:
                report.errors.append(f"{where}: {c.url} is private.")
                continue
            if f["fork"]:
                report.errors.append(f"{where}: {c.url} is a fork. List the original repository instead.")
                continue
            if f["commits"] == 0:
                report.errors.append(f"{where}: {c.url} has no commits.")
                continue
            # No exemption, not even for maintainers: a person is listed only by their own act (the user's decision, 2026-12-02).
            if owner_is_user and f["ownerLogin"].lower() != author_l:
                report.errors.append(f"{where}: {c.url} is a personal repository owned by {f['ownerLogin']}. Personal repositories are listed only by their owner; "
                                     f"ask them to submit it. Organisation repositories can be listed by anyone.")
                continue
            if f["archived"]:
                report.warnings.append(f"{where}: {c.url} is archived. Its past activity still counts; fine to keep.")
            created = dt.datetime.fromisoformat(f["createdAt"].replace("Z", "+00:00"))
            if (now - created).days < NEW_REPO_DAYS or f["commits"] < FEW_COMMITS:
                report.warnings.append(f"{where}: {c.url} is new or small ({f['commits']} commits, created {created.date()}). A maintainer will check it is a real project.")
            if not f["signals"]:
                report.warnings.append(f"{where}: no crypto code found in {c.url} (dependencies, contract languages, topics). "
                                       f"The registry is for crypto/web3 projects; a maintainer will check.")
            if c.args[0] == registry.UNCLASSIFIED:
                hint = ", ".join(f["suggested"][:3]) or "no suggestion"
                report.notes.append(f"{where}: Unclassified; the code suggests: {hint}. A maintainer picks the ecosystem before merging.")
            elif f["suggested"] and c.args[0] not in f["suggested"]:
                report.notes.append(f"{where}: listed under {c.args[0]}; the code suggests {', '.join(f['suggested'][:3])}.")
            sig = "; ".join(f["signals"][:4]) or "none"
            report.accepted.append(f"{c.url} -> {c.args[0]} ({f['ownerType'].lower()}, {f['commits']} commits; signals: {sig})")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-dir", type=Path, help="checkout of the base branch (trusted rules and lists)")
    ap.add_argument("--head-dir", type=Path, help="checkout of the pull request")
    ap.add_argument("--diff", type=Path, help="output of git diff --name-status base...head")
    ap.add_argument("--pr-author", help="login of the pull request's author, from the GitHub event")
    ap.add_argument("--summary", type=Path, help="also write the report here (Markdown)")
    ap.add_argument("--offline", action="store_true", help="skip the GitHub checks")
    a = ap.parse_args()

    report = Report()
    if a.diff:
        if not (a.base_dir and a.head_dir and a.pr_author):
            ap.error("--diff needs --base-dir, --head-dir and --pr-author")
        check_pr(a.base_dir, a.head_dir, parse_diff(a.diff.read_text()), a.pr_author, a.offline, report)
    else:
        check_whole(a.base_dir or registry.ROOT, report)

    text = report.markdown()
    print(text)
    if a.summary:
        a.summary.write_text(text, encoding="utf-8")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
