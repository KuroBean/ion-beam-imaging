"""Move experiments between run logs (results/runlog.sqlite on different machines).

select_rows() picks one experiment's rows (B0 studies by study_id, agent runs by run_id) from a run log; it is shared
by scripts/export_run.py (write them to a small standalone file) and scripts/import_run.py (merge them, plus the job
folders, into this machine's results/).
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

TABLES = ("jobs", "metrics", "studies", "agent_runs", "agent_rounds", "agent_calls")
Rows = dict[str, list[dict]]


def connect_ro(db: Path | str) -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{Path(db).resolve().as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def table_sql(con: sqlite3.Connection) -> dict[str, str]:
    return {n: s for n, s in con.execute("select name, sql from sqlite_master where type = 'table'") if n in TABLES}


def primary_key(con: sqlite3.Connection, table: str) -> list[str]:
    cols = sorted((r[5], r[1]) for r in con.execute(f"pragma table_info({table})") if r[5])
    return [c for _, c in cols]


def select_rows(con: sqlite3.Connection, studies: list[str] = (), runs: list[str] = ()) -> Rows:
    """Rows of the given B0 / standalone studies and agent runs:
      jobs, metrics   jobs of each study (by study_id) and jobs tagged with each run (config_json tags.run_id)
      studies         each study, and the agent's own studies (<run_id>-rNN)
      agent_*         rows of each run"""
    con.row_factory = sqlite3.Row
    out: Rows = {t: [] for t in TABLES}
    seen: dict[str, set] = {t: set() for t in TABLES}

    def add(table: str, where: str, args: tuple) -> None:
        for r in con.execute(f"select * from {table} where {where}", args):
            d = dict(r)
            key = tuple(d.values())
            if key not in seen[table]:
                seen[table].add(key)
                out[table].append(d)

    job_ids: list[str] = []
    for s in studies:
        job_ids += [r[0] for r in con.execute("select job_id from jobs where study_id = ?", (s,))]
        add("studies", "study_id = ?", (s,))
    for run in runs:
        for jid, cj in con.execute("select job_id, config_json from jobs where config_json like ?", (f"%{run}%",)):
            if json.loads(cj or "{}").get("tags", {}).get("run_id") == run:
                job_ids.append(jid)
        add("studies", "study_id like ?", (f"{run}-r%",))
        for t in ("agent_runs", "agent_rounds", "agent_calls"):
            add(t, "run_id = ?", (run,))
    for jid in dict.fromkeys(job_ids):
        add("jobs", "job_id = ?", (jid,))
        add("metrics", "job_id = ?", (jid,))
    return out


def rename_text(s, renames: dict[str, str]):
    """Replace each old run id by its new one in a text value (other values unchanged)."""
    if not isinstance(s, str):
        return s
    for old, new in renames.items():
        s = s.replace(old, new)
    return s


def rename_rows(rows: Rows, renames: dict[str, str]) -> Rows:
    """Every text column, so ids, tags inside config_json, record_json, call ids and variant ids stay consistent."""
    if not renames:
        return rows
    return {t: [{k: rename_text(v, renames) for k, v in r.items()} for r in rs] for t, rs in rows.items()}


_RESULTS_SPLIT = re.compile(r"[\\/]results[\\/]")


def relocate_call_dirs(rows: Rows, results: Path) -> None:
    """agent_calls.call_dir is an absolute path on the machine that ran it: point it into this results/."""
    for r in rows.get("agent_calls", []):
        cd = r.get("call_dir")
        if not cd:
            continue
        parts = _RESULTS_SPLIT.split(cd)
        if len(parts) > 1:
            r["call_dir"] = str(results.joinpath(*re.split(r"[\\/]", parts[-1])))


def write_rows(con: sqlite3.Connection, rows: Rows, mode: str = "insert or replace") -> dict[str, int]:
    n = {}
    for t, rs in rows.items():
        for r in rs:
            cols = list(r)
            con.execute(f"{mode} into {t} ({','.join(cols)}) values ({','.join('?' * len(cols))})",
                        [r[c] for c in cols])
        n[t] = len(rs)
    return n
