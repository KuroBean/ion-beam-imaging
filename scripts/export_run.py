"""Export one experiment's rows from the run log into a small standalone SQLite file, to move results between machines.

    python scripts/export_run.py OUT.sqlite [--study B0_STUDY_ID ...] [--run AGENT_RUN_ID ...] [--db SRC.sqlite]

Copies, with the run log's own table definitions (selection: ionopt.transfer.select_rows):
  jobs, metrics   jobs of each --study (by study_id) and jobs tagged with each --run (config_json tags.run_id)
  studies         each --study, and the agent's own studies (<run_id>-rNN)
  agent_runs, agent_rounds, agent_calls   rows of each --run
The output is a complete run log for those rows, usable by scripts/compare_b0_agent.py (--b0-db / --agent-db).
Reads the run log read-only, so it is safe while a run is writing to it. OUT is replaced.
To merge another machine's runs (rows and job folders) into this results/, use scripts/import_run.py instead.
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

from ionopt.config import load_config
from ionopt.transfer import TABLES, connect_ro, select_rows, table_sql, write_rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out")
    ap.add_argument("--study", action="append", default=[])
    ap.add_argument("--run", action="append", default=[])
    ap.add_argument("--db", type=Path, default=None, help="run log to read (default: this machine's)")
    a = ap.parse_args()
    if not (a.study or a.run):
        raise SystemExit("give at least one --study or --run")

    src = connect_ro(a.db or load_config(None).path("db_path"))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    dst = sqlite3.connect(str(out))
    for sql in table_sql(src).values():
        dst.execute(sql)
    write_rows(dst, select_rows(src, a.study, a.run))
    dst.commit()
    counts = {t: dst.execute(f"select count(*) from {t}").fetchone()[0] for t in TABLES}
    dst.close()
    print(f"written: {out} ({out.stat().st_size / 1e6:.1f} MB) {counts}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
