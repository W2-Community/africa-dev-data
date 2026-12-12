#!/usr/bin/env python3
"""
Prepares the quarterly pull request to Electric Capital's open-dev-data: the
registry's accepted, classified repositories that Electric Capital does not
track yet, as one migration file in their format. Maintainers only.

    python tools/upstream.py --ec-repos ec_repos.txt [--out <file>] [--record]

ec_repos.txt holds one repository URL per line, the repositories Electric
Capital already tracks. Make it from their published data, for example from a
snapshot's repos.parquet:

    duckdb -noheader -list -c "SELECT link FROM 'repos.parquet'" > ec_repos.txt

Unclassified repositories are never sent: Electric Capital needs a real
ecosystem.

Removals are passed on. A repository this registry sent before and has since
removed gets a reprem line, so an owner's removal reaches Electric Capital
too. What was sent before is read from releases/upstream/, which --record
writes: use --record for the file you actually send, and commit it. Only
repositories this registry sent are ever removed upstream, never ones Electric
Capital found by itself.

Before opening the pull request, check the file with Electric Capital's own
tool, because their ecosystem names change between our refreshes:

    uv tool install open-dev-data
    cp <file> <fork of electric-capital/open-dev-data>/migrations/
    cd <fork> && open-dev-data validate

Then open the pull request from that fork. Electric Capital reviews it on its
own schedule.
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import registry  # noqa: E402

SENT_DIR = registry.ROOT / "releases" / "upstream"


def sent_before(directory: Path) -> dict[tuple[str, str], dict]:
    """What earlier files asked Electric Capital to hold: (ecosystem, url) -> details, after their removals."""
    if not directory.is_dir():
        return {}
    state, _, _ = registry.load_state(directory)
    return state.pairs


def build(current: list[dict], tracked: set[str], sent: dict[tuple[str, str], dict]) -> tuple[list[str], list[str]]:
    """Returns (repadd lines, reprem lines) for the next file to Electric Capital."""
    classified = [r for r in current if r["ecosystem"] != registry.UNCLASSIFIED]
    here = {(r["ecosystem"], r["url"].lower()) for r in classified}
    adds = [f"repadd {registry.quote(r['ecosystem'])} {r['url']}" + "".join(f" {t}" for t in r["tags"])
            for r in classified if r["url"].lower() not in tracked and (r["ecosystem"], r["url"].lower()) not in sent]
    removals = [f"reprem {registry.quote(v['ecosystem'])} {v['url']}"
                for k, v in sorted(sent.items(), key=lambda kv: (kv[1]["url"].lower(), kv[1]["ecosystem"])) if k not in here]
    return adds, removals


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ec-repos", type=Path, required=True, help="one URL per line: repositories Electric Capital already tracks")
    ap.add_argument("--out", type=Path, help="write the migration here (default: print it)")
    ap.add_argument("--record", action="store_true", help="also save the file under releases/upstream/; do this for the file you send, and commit it")
    ap.add_argument("--sent-dir", type=Path, default=SENT_DIR, help=argparse.SUPPRESS)
    a = ap.parse_args()

    state, _, problems = registry.load_state(registry.ROOT / "migrations")
    if problems:
        print("The registry has problems; run tools/validate.py first.", file=sys.stderr)
        return 1
    tracked = set()
    for line in a.ec_repos.read_text(encoding="utf-8").splitlines():
        try:
            tracked.add(registry.normalise_url(line)[0].lower())
        except registry.ParseError:
            continue

    adds, removals = build(state.repos(), tracked, sent_before(a.sent_dir))
    held = sum(1 for r in state.repos() if r["ecosystem"] == registry.UNCLASSIFIED)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H%M%S")
    lines = [
        "# Repositories from Africa Dev Data (https://github.com/W2-Community/africa-dev-data),",
        "# each accepted there through a public, reviewed pull request.",
    ]
    lines += adds
    if removals:
        lines += ["# Removed from Africa Dev Data since they were sent, at their owners' request or by review."] + removals
    text = "\n".join(lines) + "\n"
    name = f"{stamp}_africa_dev_data"
    print(f"{len(adds)} repositories to send; {len(removals)} removals to pass on; {held} Unclassified held back; file name: {name}", file=sys.stderr)
    if not adds and not removals:
        print("Nothing to send.", file=sys.stderr)
        return 0
    if a.record:
        a.sent_dir.mkdir(parents=True, exist_ok=True)
        (a.sent_dir / name).write_text(text, encoding="utf-8")
        print(f"recorded in {a.sent_dir / name}; commit it", file=sys.stderr)
    if a.out:
        a.out.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
