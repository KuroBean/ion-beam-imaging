"""Where things live under results/: job (solve) folders, study reports, run folders.

Job folders are grouped by the experiment they belong to:

    results/runs/<run_id>/jobs/<job_id>/        jobs tagged with an agent run (tags.run_id)
    results/studies/<study_id>/jobs/<job_id>/   other optimizer studies (B0, standalone; tags.study_id)
    results/misc/jobs/<job_id>/                 everything else (single runs, fidelity checks, dev tests)

Older layouts kept every job flat as results/<job_id>/; job_dir() still finds those, so code works before and after
scripts/reorganize_results.py. Always go through job_dir() / new_job_dir() instead of building results/<job_id>.

Study reports (report_<study>.html + _history.png):

    results/runs/<run_id>/report/studies/   for an agent run's own optimizer rounds (<run_id>-rNN)
    results/studies/<study_id>/             for every other study
"""
from __future__ import annotations

import os
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

JOB_ID_RE = re.compile(r"^[0-9a-f]{32}$")
ROUND_STUDY_RE = re.compile(r"^(?P<run>.+)-r\d{2,}$")

_index: dict[str, dict[str, Path]] = {}     # results root -> {job_id: folder}


def _root(where: Any) -> Path:
    """results/ from a Config (paths.results_dir) or a path."""
    if hasattr(where, "path"):
        return Path(where.path("results_dir"))
    return Path(where)


def _safe(name: str) -> str:
    """A tag value as one folder name."""
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(name)).strip(" .")
    return s or "_"


def group_dir(where: Any, run_id: str | None = None, study_id: str | None = None) -> Path:
    """Folder holding the job folders of one run / study (see module doc)."""
    root = _root(where)
    if run_id:
        return root / "runs" / _safe(run_id) / "jobs"
    if study_id:
        return root / "studies" / _safe(study_id) / "jobs"
    return root / "misc" / "jobs"


def group_dir_for_tags(where: Any, tags: dict | None) -> Path:
    tags = tags or {}
    return group_dir(where, tags.get("run_id"), tags.get("study_id"))


def _job_parents(root: Path) -> Iterator[Path]:
    yield root
    for kind in ("runs", "studies"):
        base = root / kind
        if base.is_dir():
            with os.scandir(base) as it:
                for e in it:
                    if e.is_dir():
                        yield Path(e.path) / "jobs"
    yield root / "misc" / "jobs"


def _scan(root: Path) -> dict[str, Path]:
    idx: dict[str, Path] = {}
    for parent in _job_parents(root):
        if not parent.is_dir():
            continue
        with os.scandir(parent) as it:
            for e in it:
                if e.is_dir() and JOB_ID_RE.match(e.name):
                    idx.setdefault(e.name, Path(e.path))
    _index[str(root.resolve())] = idx
    return idx


def refresh(where: Any) -> None:
    """Forget the cached folder index (after moving folders)."""
    _index.pop(str(_root(where).resolve()), None)


def find_job_dir(where: Any, job_id: str) -> Path | None:
    """The existing folder of a job, or None."""
    root = _root(where)
    key = str(root.resolve())
    idx = _index.get(key)
    if idx is not None:
        d = idx.get(job_id)
        if d is not None and d.is_dir():
            return d
    flat = root / job_id
    if flat.is_dir():
        return flat
    d = _scan(root).get(job_id)            # new folder (another process) or first lookup
    return d if d is not None and d.is_dir() else None


def job_dir(where: Any, job_id: str) -> Path:
    """Folder of a job: the existing one wherever it is, else the flat path results/<job_id> (which does not exist,
    so is_file() checks on it fail as before)."""
    return find_job_dir(where, job_id) or _root(where) / job_id


def new_job_dir(where: Any, job_id: str, tags: dict | None = None) -> Path:
    """Folder for a job about to be written: the existing one if it is already there (resubmission), else in its
    run / study group."""
    d = find_job_dir(where, job_id)
    if d is not None:
        return d
    d = group_dir_for_tags(where, tags) / job_id
    idx = _index.get(str(_root(where).resolve()))
    if idx is not None:
        idx[job_id] = d
    return d


def iter_job_dirs(where: Any) -> list[Path]:
    """Every job folder under results/ (both layouts)."""
    return list(_scan(_root(where)).values())


# --------------------------------------------------------------------------- study reports

def study_run_id(study_id: str) -> str | None:
    """Agent run of an optimizer round study (<run_id>-rNN), else None."""
    m = ROUND_STUDY_RE.match(study_id or "")
    return m.group("run") if m else None


def study_report_dir(where: Any, study_id: str) -> Path:
    root = _root(where)
    run = study_run_id(study_id)
    if run and (root / "runs" / _safe(run)).is_dir():
        return root / "runs" / _safe(run) / "report" / "studies"
    return root / "studies" / _safe(study_id)


def study_report_path(where: Any, study_id: str) -> Path:
    """report_<study>.html: in its new place, or the old results/report_<study>.html if only that exists."""
    root = _root(where)
    new = study_report_dir(root, study_id) / f"report_{_safe(study_id)}.html"
    old = root / f"report_{study_id}.html"
    return old if (not new.is_file() and old.is_file()) else new


def rel(target: Path | str, from_dir: Path | str) -> str:
    """Relative URL from a page's folder to a file (for links in generated HTML / Markdown)."""
    return Path(os.path.relpath(Path(target), Path(from_dir))).as_posix()
