"""Export one experiment's rows from the run log into a small standalone SQLite file, to move results between machines.

    python scripts/export_run.py OUT.sqlite [--study B0_STUDY_ID ...] [--run AGENT_RUN_ID ...]

Copies, with the run log's own table definitions:
  jobs, metrics   jobs of each --study (by study_id) and jobs tagged with each --run (config_json tags.run_id)
  studies         each --study, and the agent's own studies (<run_id>-rNN)
  agent_runs, agent_rounds, agent_calls   rows of each --run
The output is a complete run log for those rows, usable by scripts/compare_b0_agent.py (--b0-db / --agent-db).
Reads the run log read-only, so it is safe while a run is writing to it. OUT is replaced.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from ionopt.config import load_config

TABLES = ("jobs", "metrics", "studies", "agent_runs", "agent_rounds", "agent_calls")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out")
    ap.add_argument("--study", action="append", default=[])
    ap.add_argument("--run", action="append", default=[])
    a = ap.parse_args()
    if not (a.study or a.run):
        raise SystemExit("give at least one --study or --run")

    src = sqlite3.connect(f"file:{Path(load_config(None).path('db_path')).resolve().as_posix()}?mode=ro", uri=True)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    dst = sqlite3.connect(str(out))
    for name, sql in src.execute("select name, sql from sqlite_master where type = 'table'"):
        if name in TABLES:
            dst.execute(sql)

    def copy(table: str, where: str, args: tuple) -> int:
        rows = src.execute(f"select * from {table} where {where}", args).fetchall()
        if rows:
            dst.executemany(f"insert or replace into {table} values ({','.join('?' * len(rows[0]))})", rows)
        return len(rows)

    job_ids: list[str] = []
    for s in a.study:
        job_ids += [r[0] for r in src.execute("select job_id from jobs where study_id = ?", (s,))]
        copy("studies", "study_id = ?", (s,))
    for r in a.run:
        for jid, cj in src.execute("select job_id, config_json from jobs where config_json like ?", (f"%{r}%",)):
            if json.loads(cj or "{}").get("tags", {}).get("run_id") == r:
                job_ids.append(jid)
        copy("studies", "study_id like ?", (f"{r}-r%",))
        for t in ("agent_runs", "agent_rounds", "agent_calls"):
            copy(t, "run_id = ?", (r,))
    n = {"jobs": 0, "metrics": 0}
    for jid in dict.fromkeys(job_ids):
        n["jobs"] += copy("jobs", "job_id = ?", (jid,))
        n["metrics"] += copy("metrics", "job_id = ?", (jid,))
    dst.commit()
    counts = {t: dst.execute(f"select count(*) from {t}").fetchone()[0] for t in TABLES}
    dst.close()
    print(f"written: {out} ({out.stat().st_size / 1e6:.1f} MB) {counts}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
