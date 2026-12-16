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

A repository this registry sent and has since moved to another ecosystem is
sent again under the new one, with a reprem for the old one, even though
Electric Capital already tracks it.

Refresh ecosystems.txt first: a name Electric Capital has renamed since is
then left out of the reprem lines, because their own migration already moved
it. Before opening the pull request, check the file with Electric Capital's
own tool, because their ecosystem names change between our refreshes:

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


def build(current: list[dict], tracked: set[str], sent: dict[tuple[str, str], dict],
          live: set[str] | None = None) -> tuple[list[str], list[str]]:
    """Returns (repadd lines, reprem lines) for the next file to Electric Capital.

    live: the ecosystem names Electric Capital has now (ecosystems.txt). A name
    something was sent under that has since gone was renamed or removed by
    Electric Capital, whose own migration moved its repositories, so no line
    names it. None treats every name as live.
    """
    def is_live(eco: str) -> bool:
        return live is None or eco in live

    classified = [r for r in current if r["ecosystem"] != registry.UNCLASSIFIED]
    here = {(r["ecosystem"], r["url"].lower()) for r in classified}
    # Electric Capital tracks what this registry sent because we sent it, so a
    # reclassification here still has to reach them.
    ours = {url for (eco, url) in sent if is_live(eco)}
    adds = [f"repadd {registry.quote(r['ecosystem'])} {r['url']}" + "".join(f" {t}" for t in r["tags"])
            for r in classified if (r["ecosystem"], r["url"].lower()) not in sent
            and (r["url"].lower() not in tracked or r["url"].lower() in ours)]
    removals = [f"reprem {registry.quote(v['ecosystem'])} {v['url']}"
                for k, v in sorted(sent.items(), key=lambda kv: (kv[1]["url"].lower(), kv[1]["ecosystem"]))
                if k not in here and is_live(v["ecosystem"])]
    return adds, removals


def stranded(current: list[dict], tracked: set[str], sent: dict[tuple[str, str], dict], live: set[str]) -> list[str]:
    """Removed here, but sent under a name Electric Capital has since renamed or removed, and still
    tracked by them: build() can't name its ecosystem, so a maintainer writes that reprem by hand."""
    here = {r["url"].lower() for r in current}
    return sorted({v["url"] for v in sent.values()
                   if v["ecosystem"] not in live and v["url"].lower() not in here and v["url"].lower() in tracked})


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

    sent, live = sent_before(a.sent_dir), registry.ecosystems(registry.ROOT)
    adds, removals = build(state.repos(), tracked, sent, live)
    for url in stranded(state.repos(), tracked, sent, live):
        print(f"warning: {url} was removed here, but was sent under an ecosystem Electric Capital has since renamed "
              f"or removed. Find its ecosystem in their data and add the reprem line by hand.", file=sys.stderr)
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
