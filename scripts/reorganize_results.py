"""Group the flat results/<job_id> folders by the run / study they belong to (layout: see ionopt.paths).

    python scripts/reorganize_results.py            # dry run: what would move where
    python scripts/reorganize_results.py --apply    # move (same disk: instant), fix links, rebuild results/index.html
    python scripts/reorganize_results.py --undo results/reorg_manifest-<time>.jsonl

Moves:
  results/<job_id>/                 -> runs/<run_id>/jobs/<job_id>/      (job tagged with an agent run)
                                    -> studies/<study_id>/jobs/<job_id>/ (B0 / standalone study)
                                    -> misc/jobs/<job_id>/               (anything else)
  results/report_<study>.html, report_<study>_history.png
                                    -> runs/<run>/report/studies/ (an agent round <run>-rNN) or studies/<study>/
  results/report_b0_<tag>.html, b0_<tag>.json -> studies/
  other results/report_*.html / _history.png  -> misc/
Group: the job's job.json tags (run_id, then study_id), else its run log row.
Stays: index.html, best/, runlog.sqlite*, optuna.sqlite*, variants/, runs/<run>/ contents, fidelity_*.json.

Every move is written to results/reorg_manifest-<time>.jsonl as it happens; --undo moves them back.
Afterwards the relative links to job folders in the generated pages (results/*.html, studies/, misc/,
runs/<run>/report/) are recomputed for the new places (also after --undo), and results/index.html is rebuilt.
Do not run it while a run or the agent console is writing to results/.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
import time
from pathlib import Path

from ionopt import paths
from ionopt.config import load_config

LINK_RE = re.compile(r"(?<=[\"'(])((?:\.\./)*(?:[^\"'()\s<>]*/)?)([0-9a-f]{32})/")


def db_groups(db: Path) -> tuple[dict[str, dict], set[str]]:
    """job_id -> tags from the run log, and the known study ids."""
    tags: dict[str, dict] = {}
    studies: set[str] = set()
    if not db.is_file():
        return tags, studies
    con = sqlite3.connect(f"file:{db.resolve().as_posix()}?mode=ro", uri=True)
    for jid, sid, cj in con.execute("select job_id, study_id, config_json from jobs"):
        t = (json.loads(cj or "{}").get("tags") or {}) if cj else {}
        if sid and not t.get("study_id"):
            t["study_id"] = sid
        tags[jid] = t
        if sid:
            studies.add(sid)
    studies |= {r[0] for r in con.execute("select study_id from studies")}
    con.close()
    return tags, studies


def job_tags(d: Path, fallback: dict | None) -> dict:
    f = d / "job.json"
    if f.is_file():
        try:
            t = json.loads(f.read_text(encoding="utf-8")).get("tags") or {}
            if t.get("run_id") or t.get("study_id"):
                return t
        except (OSError, ValueError):
            pass
    return fallback or {}


def plan_moves(results: Path, db: Path) -> list[tuple[Path, Path]]:
    tags, studies = db_groups(db)
    moves = []
    for e in sorted(os.scandir(results), key=lambda e: e.name):
        p = Path(e.path)
        if e.is_dir() and paths.JOB_ID_RE.match(e.name):
            moves.append((p, paths.group_dir_for_tags(results, job_tags(p, tags.get(e.name))) / e.name))
        elif e.is_file() and e.name.startswith("report_") and e.name.endswith((".html", "_history.png")):
            stem = e.name[len("report_"):].removesuffix(".html").removesuffix("_history.png")
            if stem in studies:
                dest = paths.study_report_dir(results, stem)
            elif stem.startswith("b0_"):
                dest = results / "studies"
            else:
                dest = results / "misc"
            moves.append((p, dest / e.name))
        elif e.is_file() and re.match(r"^b0_.+\.json$", e.name):
            moves.append((p, results / "studies" / e.name))
    return moves


def page_files(results: Path) -> list[Path]:
    """Generated pages that may link to job folders (never inside job folders or call folders)."""
    out = list(results.glob("*.html"))
    for base in ("studies", "misc"):
        b = results / base
        if b.is_dir():
            out += [p for p in b.rglob("*.html") if "jobs" not in p.relative_to(b).parts]
    out += list(results.glob("runs/*/report/**/*.html")) + list(results.glob("runs/*/report/**/*.md"))
    return out


def fix_links(results: Path) -> int:
    """Point every link to a job folder (<...>/<job_id>/...) at the folder's current place."""
    paths.refresh(results)
    n = 0
    for f in page_files(results):
        try:
            s = f.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue

        def sub(m: re.Match) -> str:
            d = paths.find_job_dir(results, m.group(2))
            return m.group(0) if d is None else paths.rel(d, f.parent) + "/"

        t = LINK_RE.sub(sub, s)
        if t != s:
            f.write_text(t, encoding="utf-8")
            n += 1
    return n


def rebuild_index() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from runs_index import build
    build()


def do_moves(results: Path, moves: list[tuple[Path, Path]]) -> Path:
    man = results / f"reorg_manifest-{time.strftime('%Y%m%d-%H%M%S')}.jsonl"
    t0 = time.time()
    with man.open("a", encoding="utf-8") as fh:
        for i, (s, d) in enumerate(moves, 1):
            d.parent.mkdir(parents=True, exist_ok=True)
            os.replace(s, d)
            fh.write(json.dumps({"from": s.relative_to(results).as_posix(), "to": d.relative_to(results).as_posix()})
                     + "\n")
            fh.flush()
            if i % 500 == 0 or i == len(moves):
                print(f"  moved {i}/{len(moves)} ({time.time() - t0:.0f} s)", flush=True)
    return man


def undo(results: Path, man: Path) -> int:
    rows = [json.loads(x) for x in man.read_text(encoding="utf-8").splitlines() if x.strip()]
    back = 0
    for r in reversed(rows):
        s, d = results / r["from"], results / r["to"]
        if d.exists() and not s.exists():
            s.parent.mkdir(parents=True, exist_ok=True)
            os.replace(d, s)
            back += 1
        else:
            print(f"  skipped (not where the manifest says): {r['to']}")
    for base in ("studies", "misc", "runs"):          # remove the now-empty group folders
        b = results / base
        if b.is_dir():
            for p in sorted(b.rglob("*"), key=lambda p: len(p.parts), reverse=True):
                if p.is_dir() and not any(p.iterdir()):
                    p.rmdir()
    print(f"moved back: {back}/{len(rows)}")
    return back


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--apply", action="store_true", help="move (default: dry run)")
    ap.add_argument("--undo", type=Path, default=None, help="manifest of an earlier --apply to reverse")
    ap.add_argument("--no-index", action="store_true", help="do not rebuild results/index.html afterwards")
    ap.add_argument("--results", type=Path, default=None, help="results/ to reorganize (default: the configured one)")
    ap.add_argument("--db", type=Path, default=None, help="its run log (default: the configured one)")
    ap.add_argument("--list", action="store_true", help="dry run: print every move, not only the summary")
    a = ap.parse_args()

    cfg = load_config(None)
    results = (a.results or cfg.path("results_dir")).resolve()
    db_path = (a.db or cfg.path("db_path")).resolve()
    if a.undo:
        undo(results, a.undo)
        print(f"links fixed in {fix_links(results)} pages")
        if not a.no_index:
            rebuild_index()
        return 0

    moves = plan_moves(results, db_path)
    clash = [(s, d) for s, d in moves if d.exists()]
    summary: dict[str, int] = {}
    for s, d in moves:
        key = d.parent.relative_to(results).as_posix()
        summary[key] = summary.get(key, 0) + 1
    n_jobs = sum(1 for s, _ in moves if paths.JOB_ID_RE.match(s.name))
    print(f"{len(moves)} moves ({n_jobs} job folders, {len(moves) - n_jobs} report files) in {results}")
    for k, v in sorted(summary.items()):
        print(f"  {k:<60} {v:>5}")
    if a.list:
        for s, d in moves:
            print(f"  {s.relative_to(results).as_posix()} -> {d.relative_to(results).as_posix()}")
    if clash:
        print(f"\n{len(clash)} destinations already exist; nothing moved:")
        for s, d in clash[:20]:
            print(f"  {d.relative_to(results).as_posix()}")
        return 1
    if not a.apply:
        print("\ndry run: nothing moved. Add --apply to move.")
        return 0
    man = do_moves(results, moves)
    print(f"manifest: {man}")
    print(f"links fixed in {fix_links(results)} pages")
    if not a.no_index:
        rebuild_index()
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
