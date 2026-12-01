"""Merge experiments from another machine's results/ folder into this one (run log rows + job folders).

    python scripts/import_run.py --src D:/transfer/pc_results \
        --study b0-c3_asbuilt_einzel_nomesh-2d-run5 --run run-5-c3-nomesh-eta85 \
        --study b0-c3_asbuilt_allplates_nomesh_lv10-2d-run7 --run run-7-c3-nomesh-lv10-cold \
        --rename run-7-c3-nomesh-lv10-cold=run-7pc-c3-nomesh-lv10-cold
    ... same with --apply to do it.

--src is a copy of the other machine's results/ folder (its runlog.sqlite plus job folders, flat or grouped). Keep it
outside this results/. Without --apply nothing is written: it prints what would be merged, copied and skipped.

Selects rows like scripts/export_run.py (ionopt.transfer.select_rows). --rename OLD=NEW renames an agent run on the
way in (in every imported text field and text file, so run ids, round study ids <run>-rNN, job tags, call ids and variant ids stay
consistent). Use it when this machine already has a run with that id.

With --apply:
  1. job folders are copied into this machine's layout (ionopt.paths: runs/<run>/jobs, studies/<study>/jobs), each
     through a .partial folder so an interrupted copy is never mistaken for a finished one; the run folder
     runs/<run>/ (calls, summary, trace, report) and the variant folders the jobs use are copied without
     overwriting anything here;
  2. results/runlog.sqlite is backed up (runlog.sqlite.bak-<time>-preimport) and the rows are inserted in one
     transaction. A row whose key exists here with different content is a conflict and stops the import before
     anything is written. A row that is already here unchanged is skipped, so running the import twice is safe;
  3. reports: report_<study>.html for each imported B0 study, then scripts/agent_run_report.py for each run (which
     also rebuilds results/index.html).
Not imported: the other machine's optuna.sqlite (needed only to extend those studies) and the runs'
checkpoints.sqlite resume state is copied but not rewritten, so a renamed run cannot be resumed.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

from ionopt import paths
from ionopt.config import load_config
from ionopt.transfer import TABLES, connect_ro, primary_key, relocate_call_dirs, rename_rows, rename_text, select_rows, \
    write_rows

REPO = Path(__file__).resolve().parent.parent
TEXT_SUFFIXES = {".json", ".md", ".yaml", ".yml", ".txt", ".html", ".log"}
TEXT_MAX_BYTES = 20_000_000


def parse_renames(items: list[str]) -> dict[str, str]:
    out = {}
    for s in items:
        old, sep, new = s.partition("=")
        if not sep or not old or not new or old == new:
            raise SystemExit(f"--rename needs OLD=NEW: {s!r}")
        out[old] = new
    return out


def rewrite_text_files(files: list[Path], renames: dict[str, str]) -> int:
    """Apply the renames inside small text files that were just copied (only once: NEW may contain OLD)."""
    n = 0
    if not renames:
        return n
    for p in files:
        if p.suffix.lower() not in TEXT_SUFFIXES or p.stat().st_size > TEXT_MAX_BYTES:
            continue
        try:
            s = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        t = rename_text(s, renames)
        if t != s:
            p.write_text(t, encoding="utf-8")
            n += 1
    return n


def copy_tree_new(src: Path, dst: Path, skip_top: set[str] = frozenset()) -> tuple[list[Path], int]:
    """Copy files of src into dst that dst does not have yet (nothing is overwritten). Returns (copied files, kept)."""
    copied: list[Path] = []
    kept = 0
    for p in src.rglob("*"):
        rel = p.relative_to(src)
        if rel.parts[0] in skip_top or not p.is_file():
            continue
        q = dst / rel
        if q.exists():
            kept += 1
            continue
        q.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, q)
        copied.append(q)
    return copied, kept


def copy_job(src: Path, dst: Path) -> None:
    tmp = dst.with_name(dst.name + ".partial")
    if tmp.exists():
        shutil.rmtree(tmp)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, tmp)
    os.replace(tmp, dst)


def compare_rows(local: sqlite3.Connection, rows: dict[str, list[dict]]):
    """Split rows into new / already here / conflicting (same key, different content)."""
    new = {t: [] for t in TABLES}
    same = {t: 0 for t in TABLES}
    conflicts = []
    local.row_factory = sqlite3.Row
    for t in TABLES:
        pk = primary_key(local, t)
        for r in rows.get(t, []):
            hit = local.execute(f"select * from {t} where {' and '.join(f'{c} = ?' for c in pk)}",
                                [r[c] for c in pk]).fetchone()
            if hit is None:
                new[t].append(r)
            elif {k: hit[k] for k in r} == r:
                same[t] += 1
            else:
                diff = [k for k in r if hit[k] != r[k]]
                conflicts.append(f"{t} {dict((c, r[c]) for c in pk)}: differs in {', '.join(diff[:5])}")
    return new, same, conflicts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--src", type=Path, required=True, help="copy of the other machine's results/ folder")
    ap.add_argument("--src-db", type=Path, default=None, help="its run log (default SRC/runlog.sqlite)")
    ap.add_argument("--study", action="append", default=[], help="B0 / standalone study id (repeatable)")
    ap.add_argument("--run", action="append", default=[], help="agent run id as named on the source (repeatable)")
    ap.add_argument("--rename", action="append", default=[], help="OLD=NEW agent run id on the way in")
    ap.add_argument("--apply", action="store_true", help="do it (default: dry run)")
    ap.add_argument("--results", type=Path, default=None, help="target results/ (default: the configured one)")
    ap.add_argument("--db", type=Path, default=None, help="target run log (default: the configured one)")
    ap.add_argument("--allow-missing", action="store_true",
                    help="import the rows even if some job folders are not in the source")
    ap.add_argument("--no-reports", action="store_true", help="skip rebuilding reports after --apply")
    a = ap.parse_args()
    if not (a.study or a.run):
        raise SystemExit("give at least one --study or --run")
    renames = parse_renames(a.rename)
    for old in renames:
        if old not in a.run:
            raise SystemExit(f"--rename {old}=...: {old} is not one of the --run ids")

    cfg = load_config(None)
    results = (a.results or cfg.path("results_dir")).resolve()
    db_path = (a.db or cfg.path("db_path")).resolve()
    src_root = a.src.resolve()
    if src_root == results.resolve() or results.resolve() in src_root.parents:
        raise SystemExit("--src must be a copy outside this machine's results/ folder")
    src_db = a.src_db or src_root / "runlog.sqlite"
    if not src_db.is_file():
        raise SystemExit(f"no run log at {src_db}")

    src = connect_ro(src_db)
    raw = select_rows(src, a.study, a.run)
    found_runs = {r["run_id"] for r in raw["agent_runs"]}
    found_studies = {r["study_id"] for r in raw["studies"]}
    missing = [r for r in a.run if r not in found_runs] + [s for s in a.study if s not in found_studies]
    if missing:
        raise SystemExit(f"not in {src_db}: {', '.join(missing)}")
    variants_src = sorted({json.loads(r["config_json"] or "{}").get("variant_id") or "base" for r in raw["jobs"]}
                          - {"base"})
    rows = rename_rows(raw, renames)
    relocate_call_dirs(rows, results)

    local = sqlite3.connect(str(db_path))
    new, same, conflicts = compare_rows(local, rows)

    # ---- files to copy
    jobs = []                                      # (job_id, src dir or None, dst dir, already here)
    for r in rows["jobs"]:
        tags = json.loads(r["config_json"] or "{}").get("tags") or {}
        s = paths.find_job_dir(src_root, r["job_id"])
        here = paths.find_job_dir(results, r["job_id"])
        jobs.append((r["job_id"], s, here or paths.group_dir_for_tags(results, tags) / r["job_id"], here is not None))
    no_src = [j for j in jobs if j[1] is None and not j[3]]
    to_copy = [j for j in jobs if j[1] is not None and not j[3]]
    run_dirs = [(src_root / "runs" / r, results / "runs" / renames.get(r, r)) for r in a.run]
    variant_dirs = [(src_root / "variants" / v, results / "variants" / rename_text(v, renames)) for v in variants_src]

    print(f"source: {src_db}")
    print(f"target: {db_path}  ({'APPLY' if a.apply else 'dry run'})")
    if renames:
        print("renames: " + ", ".join(f"{o} -> {n}" for o, n in renames.items()))
    print("\nrun log rows      new   already here")
    for t in TABLES:
        print(f"  {t:<14} {len(new[t]):>6} {same[t]:>8}")
    for r in a.run:
        n = sum(1 for x in raw["jobs"] if (json.loads(x["config_json"] or "{}").get("tags") or {}).get("run_id") == r)
        nr = sum(1 for x in raw["agent_rounds"] if x["run_id"] == r)
        print(f"  run {r} -> {renames.get(r, r)}: {n} jobs, {nr} rounds")
    for s in a.study:
        print(f"  study {s}: {sum(1 for x in raw['jobs'] if x['study_id'] == s)} jobs")
    print(f"\njob folders: {len(to_copy)} to copy, {sum(j[3] for j in jobs)} already here, "
          f"{len(no_src)} missing in the source")
    for jid, _, _, _ in no_src[:10]:
        print(f"  missing: {jid}")
    if to_copy:
        groups = sorted({j[2].parent.relative_to(results).as_posix() for j in to_copy})
        print("  into: " + ", ".join(groups))
    for s, d in run_dirs + variant_dirs:
        state = "missing in source" if not s.is_dir() else "merge (keep existing files)" if d.exists() else "copy"
        print(f"folder {s.relative_to(src_root).as_posix()} -> {d.relative_to(results).as_posix()}: {state}")
    if conflicts:
        print(f"\n{len(conflicts)} CONFLICTS (same key here, different content); nothing will be written:")
        for c in conflicts[:20]:
            print("  " + c)
        return 1
    if not a.apply:
        print("\ndry run: nothing written. Add --apply to import.")
        return 0
    if no_src and not a.allow_missing:
        print(f"\n{len(no_src)} job folders are not in the source: copy them too (or pass --allow-missing).")
        return 1

    # ---- 1. files
    t0 = time.time()
    for i, (jid, s, d, _) in enumerate(to_copy, 1):
        copy_job(s, d)
        rewrite_text_files([p for p in d.rglob("*") if p.is_file()], renames)
        if i % 100 == 0 or i == len(to_copy):
            print(f"  copied {i}/{len(to_copy)} job folders ({time.time() - t0:.0f} s)", flush=True)
    for s, d in run_dirs + variant_dirs:
        if s.is_dir():
            c, k = copy_tree_new(s, d, skip_top={"jobs"})
            rewrite_text_files(c, renames)
            print(f"  {d.relative_to(results).as_posix()}: {len(c)} files copied, {k} kept")
    paths.refresh(results)

    # ---- 2. run log
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = db_path.with_name(f"{db_path.name}.bak-{stamp}-preimport")
    local.close()
    shutil.copy2(db_path, bak)
    print(f"backup: {bak}")
    local = sqlite3.connect(str(db_path))
    with local:
        n = write_rows(local, new, mode="insert")
    local.close()
    print(f"inserted: {n}")

    # ---- 3. reports
    if not a.no_reports:
        from ionopt.baseline import study_report
        for s in a.study:
            p = study_report(cfg, s)
            print(f"written: {p}")
        for r in a.run:
            rid = renames.get(r, r)
            subprocess.run([sys.executable, str(REPO / "scripts" / "agent_run_report.py"), rid], check=False)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
