#!/usr/bin/env python3
"""
Rewrites ecosystems.txt from an Electric Capital data snapshot.

    python tools/refresh_ecosystems.py --latest            # download the newest snapshot's two small tables
    python tools/refresh_ecosystems.py --snapshot <dir>    # or use a snapshot already on disk
    python tools/refresh_ecosystems.py --latest --check    # change nothing; exit 1 if the list is out of date

Keeps crypto ecosystems that are neither a category nor virtual, plus stacks
(non-virtual children of "Tech Stacks"): the same rule the dashboard uses for
what it publishes. Needs duckdb (`pip install duckdb`). Maintainers only.

The Developer Report is computed from Electric Capital's data and matches a
registry repository to an ecosystem by their exact name, so this list has to
stay theirs. They add and rename ecosystems every week. A name missing here is
refused by the check; a name they have renamed still passes here and then
matches nothing in the report. So the list is checked monthly
(.github/workflows/ecosystems.yml) and refreshed in a reviewed pull request.
A name that disappears while the registry still uses it is reported: it was
renamed or removed upstream. The pull request that refreshes the list also
moves those repositories, in a new migration file that reprems each one and
repadds it under the new name. The check refuses the refresh until it does.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import registry  # noqa: E402

ROOT = registry.ROOT
TECH_STACKS_ID = 16854
BASE_URL = "https://data.opendevdata.org"
TABLES = ("ecosystems.parquet", "ecosystems_child_ecosystems.parquet")
HEADERS = {"User-Agent": "africa-dev-data (+https://github.com/W2-Community/africa-dev-data)"}


def _open(url: str):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=300)


def download_latest(dest: Path) -> str:
    """Fetches the two taxonomy tables of the newest snapshot. Returns its version."""
    with _open(f"{BASE_URL}/manifest.json") as r:
        manifest = json.load(r)
    version = manifest["dataset"]["version"]
    resources = manifest.get("resources") or manifest["dataset"]["resources"]
    for name in TABLES:
        res = next(x for x in resources if Path(x["path"]).name == name)
        with _open(BASE_URL + res["path"]) as r:
            data = r.read()
        if len(data) != res["size_bytes"]:
            raise SystemExit(f"{name}: got {len(data):,} bytes of {res['size_bytes']:,}; try again")
        (dest / name).write_bytes(data)
    return version


def names_in(d: Path) -> list[str]:
    import duckdb

    return [r[0] for r in duckdb.sql(f"""
        SELECT DISTINCT name FROM '{d / 'ecosystems.parquet'}'
        WHERE (is_crypto = 1 AND is_category = 0 AND is_virtual = 0)
           OR id IN (SELECT c.child_id FROM '{d / 'ecosystems_child_ecosystems.parquet'}' c
                     JOIN '{d / 'ecosystems.parquet'}' x ON x.id = c.child_id
                     WHERE c.parent_id = {TECH_STACKS_ID} AND x.is_virtual = 0)
        ORDER BY lower(name)""").fetchall()]


def compare(old: set[str], new: set[str], in_use: set[str]) -> tuple[list[str], list[str], list[str]]:
    """Returns (added, removed, removed while the registry still uses them)."""
    removed = sorted(old - new, key=str.lower)
    return sorted(new - old, key=str.lower), removed, [n for n in removed if n in in_use]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--snapshot", type=Path, help="directory with ecosystems.parquet and ecosystems_child_ecosystems.parquet")
    src.add_argument("--latest", action="store_true", help="download the newest snapshot's two tables")
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 if ecosystems.txt would change")
    a = ap.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        if a.latest:
            d = Path(tmp)
            version = download_latest(d)
        else:
            d, version = a.snapshot, a.snapshot.name
        names = names_in(d)

    old = registry.load_lines(ROOT / "ecosystems.txt")
    state, _, _ = registry.load_state(ROOT / "migrations")
    in_use = {r["ecosystem"] for r in state.repos()}
    added, removed, broken = compare(old, set(names), in_use)

    print(f"snapshot {version}: {len(names)} ecosystems; {len(added)} new, {len(removed)} gone")
    for label, items in (("New", added), ("Gone (renamed or removed by Electric Capital)", removed)):
        if items:
            print(f"\n{label}:")
            print("\n".join(f"  {n}" for n in items))
    if broken:
        print("\nStill used by the registry. In the pull request that refreshes the list, move each repository "
              "listed under these names (reprem it, then repadd it under the new name):")
        print("\n".join(f"  {n}" for n in broken))

    if a.check:
        if added or removed:
            print("\necosystems.txt is out of date. Run tools/refresh_ecosystems.py --latest and open a pull request.")
            return 1
        print("ecosystems.txt is current.")
        return 0

    header = ("# Electric Capital ecosystem names a submission may use (published crypto ecosystems and stacks).\n"
              f"# Snapshot {version}. Refresh with tools/refresh_ecosystems.py. \"Unclassified\" is also accepted.\n")
    (ROOT / "ecosystems.txt").write_text(header + "\n".join(names) + "\n", encoding="utf-8")
    print(f"\n{len(names)} ecosystems written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
