#!/usr/bin/env python3
"""
Finds your crypto repositories on GitHub and drafts your submission.

    python tools/scan.py                       # you (from `gh auth`), repositories you own
    python tools/scan.py --include-orgs        # also your organisations' repositories
    python tools/scan.py --community web3bridge --write   # write migrations/<now>_<you>

It lists every public, non-fork repository you own (all pages, so hundreds are
fine), keeps the ones with crypto code (dependencies, contract languages,
topics), skips ones already in the registry, and suggests an ecosystem for
each. Nothing is submitted: review the file, then open a pull request.

Private repositories are never listed. Personal repositories of other people
are never listed: only their owners can submit them.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import github  # noqa: E402
import registry  # noqa: E402


def current_login() -> str:
    try:
        return subprocess.run(["gh", "api", "user", "--jq", ".login"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        raise SystemExit("Could not read your GitHub login. Run `gh auth login`, or pass --user.")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--user", help="GitHub login (default: the logged-in gh user)")
    ap.add_argument("--include-orgs", action="store_true", help="also list repositories of organisations you belong to")
    ap.add_argument("--all", action="store_true", help="also list repositories with no crypto signal, marked as such")
    ap.add_argument("--community", help="community slug from communities.txt, written as the file's header")
    ap.add_argument("--write", action="store_true", help="write the draft to migrations/")
    ap.add_argument("--json", action="store_true", help="print the candidates as JSON (for agents)")
    a = ap.parse_args()

    login = a.user or current_login()
    if a.community and a.community.lower() not in registry.communities():
        raise SystemExit(f"Unknown community '{a.community}'. Known: {', '.join(sorted(registry.communities()))}")

    state, _, _ = registry.load_state(registry.ROOT / "migrations")
    listed = {url for (_, url) in state.pairs}
    known_ecos = registry.ecosystems()

    repos = github.user_repos(login, include_orgs=a.include_orgs)
    candidates = []
    for r in repos:
        if r["private"] or r["fork"] or r["commits"] == 0:
            continue
        if r["ownerType"] == "User" and r["ownerLogin"].lower() != login.lower():
            continue  # someone else's personal repository: theirs to submit
        crypto = bool(r["signals"])
        if not crypto and not a.all:
            continue
        url = f"https://github.com/{r['nameWithOwner']}"
        if url.lower() in listed:
            continue
        eco = next((e for e in r["suggested"] if e in known_ecos), registry.UNCLASSIFIED)
        candidates.append({"url": url, "ecosystem": eco, "crypto": crypto, "signals": r["signals"],
                           "owner": r["ownerType"].lower(), "commits": r["commits"], "description": r["description"][:120]})

    if a.json:
        print(json.dumps({"login": login, "scanned": len(repos), "candidates": candidates}, indent=2))
    else:
        print(f"{login}: {len(repos)} public repositories scanned, {len(candidates)} to submit.\n")
        for c in candidates:
            flag = "" if c["crypto"] else "  [no crypto signal: remove unless it is a crypto project]"
            print(f"  {c['ecosystem']:<20} {c['url']}{flag}")
            if c["signals"]:
                print(f"  {'':<20} signals: {'; '.join(c['signals'][:4])}")

    if not candidates:
        return 0
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H%M%S")
    slug = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in login.lower())
    lines = [f"-- Submitted by {login} with tools/scan.py. Check each line before opening the pull request.",
             "-- Change Unclassified to an ecosystem from ecosystems.txt if you know it; otherwise a maintainer will."]
    if a.community:
        lines.insert(0, f"-- community: {a.community.lower()}")
    lines += [f"repadd {registry.quote(c['ecosystem'])} {c['url']}" for c in candidates]
    text = "\n".join(lines) + "\n"
    if a.write:
        path = registry.ROOT / "migrations" / f"{stamp}_{slug}"
        path.write_text(text, encoding="utf-8")
        print(f"\nWrote {path.relative_to(registry.ROOT)}. Review it, then open a pull request.", file=sys.stderr)
    elif not a.json:
        print("\nDraft (run with --write to save it):\n")
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
