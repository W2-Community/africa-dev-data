#!/usr/bin/env python3
"""
Rewrites ecosystems.txt from an Electric Capital data snapshot.

    python tools/refresh_ecosystems.py --snapshot <dir with ecosystems.parquet and ecosystems_child_ecosystems.parquet>

Keeps crypto ecosystems that are neither a category nor virtual, plus stacks
(non-virtual children of "Tech Stacks"): the same rule the dashboard uses for
what it publishes. Needs duckdb (`pip install duckdb`). Maintainers only.
"""

from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TECH_STACKS_ID = 16854


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--snapshot", type=Path, required=True)
    a = ap.parse_args()
    import duckdb

    d = a.snapshot
    names = [r[0] for r in duckdb.sql(f"""
        SELECT DISTINCT name FROM '{d / 'ecosystems.parquet'}'
        WHERE (is_crypto = 1 AND is_category = 0 AND is_virtual = 0)
           OR id IN (SELECT c.child_id FROM '{d / 'ecosystems_child_ecosystems.parquet'}' c
                     JOIN '{d / 'ecosystems.parquet'}' x ON x.id = c.child_id
                     WHERE c.parent_id = {TECH_STACKS_ID} AND x.is_virtual = 0)
        ORDER BY lower(name)""").fetchall()]
    header = ("# Electric Capital ecosystem names a submission may use (published crypto ecosystems and stacks).\n"
              f"# Snapshot {d.name}. Refresh with tools/refresh_ecosystems.py. \"Unclassified\" is also accepted.\n")
    (ROOT / "ecosystems.txt").write_text(header + "\n".join(names) + "\n", encoding="utf-8")
    print(f"{len(names)} ecosystems written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
