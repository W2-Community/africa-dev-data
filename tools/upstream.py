#!/usr/bin/env python3
"""
Prepares the quarterly pull request to Electric Capital's open-dev-data: the
registry's accepted, classified repositories that Electric Capital does not
track yet, as one migration file in their format. Maintainers only.

    python tools/upstream.py --ec-repos ec_repos.txt [--out <file>]

ec_repos.txt holds one repository URL per line, the repositories Electric
Capital already tracks. Make it from their published data, for example from a
snapshot's repos.parquet:

    duckdb -noheader -list -c "SELECT link FROM 'repos.parquet'" > ec_repos.txt

Unclassified repositories are never sent: Electric Capital needs a real
ecosystem. Copy the output into a fork of electric-capital/open-dev-data under
migrations/ and open the pull request from there.
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import registry  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ec-repos", type=Path, required=True, help="one URL per line: repositories Electric Capital already tracks")
    ap.add_argument("--out", type=Path, help="write the migration here (default: print it)")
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

    rows = [r for r in state.repos() if r["ecosystem"] != registry.UNCLASSIFIED and r["url"].lower() not in tracked]
    held = sum(1 for r in state.repos() if r["ecosystem"] == registry.UNCLASSIFIED)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H%M%S")
    lines = [
        "# Repositories from Africa Dev Data (https://github.com/W2-Community/africa-dev-data),",
        "# each accepted there through a public, reviewed pull request.",
    ]
    lines += [f"repadd {registry.quote(r['ecosystem'])} {r['url']}" + ("".join(f" {t}" for t in r["tags"])) for r in rows]
    text = "\n".join(lines) + "\n"
    print(f"{len(rows)} repositories to send; {held} Unclassified held back; file name: {stamp}_africa_dev_data", file=sys.stderr)
    if a.out:
        a.out.write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
