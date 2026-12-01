"""Grouped results layout (ionopt.paths), importing another machine's runs, reorganizing a flat results/."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from ionopt import paths
from ionopt.backends.mock import MockBackend
from ionopt.runlog import RunLog

from helpers import einzel_job

REPO = Path(__file__).resolve().parent.parent
HEX = "0123456789abcdef0123456789abcdef"


def test_paths_groups_and_lookup(tmp_path):
    r = tmp_path / "results"
    assert paths.group_dir(r, "run-a", "run-a-r01") == r / "runs" / "run-a" / "jobs"
    assert paths.group_dir(r, None, "b0-x") == r / "studies" / "b0-x" / "jobs"
    assert paths.group_dir(r) == r / "misc" / "jobs"
    assert paths.job_dir(r, HEX) == r / HEX                    # unknown: the flat path
    (r / HEX).mkdir(parents=True)
    assert paths.job_dir(r, HEX) == r / HEX                    # old flat layout still found
    nested = paths.new_job_dir(r, "f" * 32, {"run_id": "run-a", "study_id": "run-a-r01"})
    nested.mkdir(parents=True)
    paths.refresh(r)
    assert paths.job_dir(r, "f" * 32) == nested
    assert set(paths.iter_job_dirs(r)) == {r / HEX, nested}
    # study reports: next to the agent run if it exists, else under studies/
    assert paths.study_report_dir(r, "run-a-r01") == r / "runs" / "run-a" / "report" / "studies"
    assert paths.study_report_dir(r, "run-zz-r01") == r / "studies" / "run-zz-r01"
    assert paths.rel(r / "runs" / "x" / "jobs" / HEX, r / "runs" / "y" / "report") == f"../../x/jobs/{HEX}"


def test_backend_writes_into_the_group(cfg_tmp):
    b = MockBackend(cfg_tmp)
    job = einzel_job(cfg_tmp, tags={"run_id": "run-a", "study_id": "run-a-r01"})
    res = b.run(job)
    assert Path(res.result_dir) == cfg_tmp.path("results_dir") / "runs" / "run-a" / "jobs" / job.job_id
    assert b.status(job.job_id) == "done"


def _machine(root: Path, cfg, run_id: str, n_agent: int = 2, flat: bool = True, b0: str = "b0-s"):
    """A results/ folder as another machine would have it: one agent run, one B0 study."""
    c = cfg.with_overrides([f"paths.results_dir={(root / 'results').as_posix()}",
                            f"paths.db_path={(root / 'results' / 'runlog.sqlite').as_posix()}"])
    b = MockBackend(c)
    ids = {"agent": [], "b0": []}
    with RunLog(c.path("db_path")) as rl:
        for i in range(n_agent):
            j = einzel_job(c, tags={"run_id": run_id, "study_id": f"{run_id}-r01", "purpose": "agent"})
            rl.record_job(j, b.run(j))
            ids["agent"].append(j.job_id)
        j = einzel_job(c, tags={"study_id": b0, "purpose": "optimize"})
        rl.record_job(j, b.run(j))
        ids["b0"].append(j.job_id)
        rl.start_study(b0, "example_einzel", "tpe", 0, 1, "2d")
        rl.start_study(f"{run_id}-r01", f"{run_id}-r01", "tpe", 0, 2, "2d")
        rl.start_agent_run(run_id, "agent", "c", 0, {}, "s", "c", "a", "h", [f"author goal: test {run_id}"])
        rl.record_round(run_id, {"round": 1, "study_id": f"{run_id}-r01", "best_job_id": ids["agent"][0]})
        cdir = c.path("results_dir") / "runs" / run_id / "calls" / "r01_planner_0"
        cdir.mkdir(parents=True)
        (cdir / "output.json").write_text(json.dumps({"run": run_id}), encoding="utf-8")
        rl.record_agent_call(f"{run_id}/r01_planner_0", run_id, 1, "planner", "m", "C:\\pc\\results\\runs\\"
                             f"{run_id}\\calls\\r01_planner_0", "p", None, {}, {}, None, 1.0, 0.1, 0, None)
    (c.path("results_dir") / "runs" / run_id / "summary.json").write_text(json.dumps({"run_id": run_id}))
    if flat:                                            # the other machine still has results/<job_id>
        for d in paths.iter_job_dirs(c):
            os.replace(d, c.path("results_dir") / d.name)
        for p in sorted((c.path("results_dir")).rglob("jobs"), reverse=True):
            shutil.rmtree(p)
        paths.refresh(c)
    return c, ids


def _script(name, *args):
    return subprocess.run([sys.executable, str(REPO / "scripts" / name), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8")


def test_import_with_rename(cfg, tmp_path):
    src, sids = _machine(tmp_path / "pc", cfg, "run-x")
    dst, _ = _machine(tmp_path / "here", cfg, "run-x", n_agent=1, flat=False, b0="b0-local")     # same run id already here
    sres, dres, ddb = src.path("results_dir"), dst.path("results_dir"), dst.path("db_path")
    common = ["--src", sres, "--results", dres, "--db", ddb, "--study", "b0-s", "--run", "run-x", "--no-reports"]

    p = _script("import_run.py", *common, "--apply")
    assert p.returncode == 1 and "CONFLICTS" in p.stdout, p.stdout + p.stderr        # run-x exists here

    common += ["--rename", "run-x=run-x-pc"]
    p = _script("import_run.py", *common)
    assert p.returncode == 0 and "dry run" in p.stdout, p.stdout + p.stderr
    assert not (dres / "runs" / "run-x-pc").exists()
    p = _script("import_run.py", *common, "--apply")
    assert p.returncode == 0, p.stdout + p.stderr

    paths.refresh(dres)
    for jid in sids["agent"]:
        d = paths.find_job_dir(dres, jid)
        assert d == dres / "runs" / "run-x-pc" / "jobs" / jid
        tags = json.loads((d / "job.json").read_text())["tags"]
        assert tags["run_id"] == "run-x-pc" and tags["study_id"] == "run-x-pc-r01"
    assert paths.find_job_dir(dres, sids["b0"][0]) == dres / "studies" / "b0-s" / "jobs" / sids["b0"][0]
    assert json.loads((dres / "runs" / "run-x-pc" / "summary.json").read_text())["run_id"] == "run-x-pc"
    assert (dres / "runs" / "run-x-pc" / "calls" / "r01_planner_0" / "output.json").is_file()
    with RunLog(ddb) as rl:
        assert {r["run_id"] for r in rl._rows("select run_id from agent_runs")} == {"run-x", "run-x-pc"}
        jobs = rl.jobs("run-x-pc-r01")
        assert sorted(j["job_id"] for j in jobs) == sorted(sids["agent"])
        assert all(json.loads(j["config_json"])["tags"]["run_id"] == "run-x-pc" for j in jobs)
        call = rl._rows("select * from agent_calls where run_id='run-x-pc'")[0]
        assert call["call_id"] == "run-x-pc/r01_planner_0"
        assert Path(call["call_dir"]) == dres / "runs" / "run-x-pc" / "calls" / "r01_planner_0"
        assert len(rl._rows("select * from agent_rounds where run_id='run-x'")) == 1    # local run untouched
    assert list(ddb.parent.glob("runlog.sqlite.bak-*-preimport"))

    p = _script("import_run.py", *common, "--apply")                                    # twice: nothing new
    assert p.returncode == 0 and "0 to copy" in p.stdout, p.stdout + p.stderr


def test_reorganize_moves_fixes_links_and_undoes(cfg, tmp_path):
    c, ids = _machine(tmp_path, cfg, "run-x")
    res = c.path("results_dir")
    a0, b0 = ids["agent"][0], ids["b0"][0]
    (res / "report_b0-s.html").write_text(f'<img src="{b0}/plots/summary.png">', encoding="utf-8")
    (res / "report_run-x-r01.html").write_text(f"<a href='{a0}/plots/'>x</a>", encoding="utf-8")
    rep = res / "runs" / "run-x" / "report"
    rep.mkdir(parents=True)
    (rep / "transcript.md").write_text(f"![b](../../../{a0}/plots/summary.png) `results/{a0}/plots/`", encoding="utf-8")
    loose = einzel_job(c)                                 # no study / run: misc
    MockBackend(c).run(loose)
    os.replace(paths.job_dir(c, loose.job_id), res / loose.job_id)
    shutil.rmtree(res / "misc")
    paths.refresh(res)

    common = ["--results", res, "--db", c.path("db_path"), "--no-index"]
    p = _script("reorganize_results.py", *common)
    assert p.returncode == 0 and "dry run" in p.stdout and (res / a0).is_dir(), p.stdout + p.stderr
    p = _script("reorganize_results.py", *common, "--apply")
    assert p.returncode == 0, p.stdout + p.stderr
    assert not any(paths.JOB_ID_RE.match(x.name) for x in res.iterdir())
    assert (res / "runs" / "run-x" / "jobs" / a0 / "job.json").is_file()
    assert (res / "studies" / "b0-s" / "jobs" / b0 / "job.json").is_file()
    assert (res / "misc" / "jobs" / loose.job_id / "job.json").is_file()
    page = (res / "studies" / "b0-s" / "report_b0-s.html").read_text()
    assert f'src="jobs/{b0}/plots/summary.png"' in page
    page = (rep / "studies" / "report_run-x-r01.html").read_text()
    assert f"href='../../jobs/{a0}/plots/'" in page
    md = (rep / "transcript.md").read_text()
    assert f"](../jobs/{a0}/plots/summary.png)" in md and f"`results/{a0}/plots/`" in md     # plain text untouched

    man = next(res.glob("reorg_manifest-*.jsonl"))
    p = _script("reorganize_results.py", *common, "--undo", man)
    assert p.returncode == 0, p.stdout + p.stderr
    assert (res / a0 / "job.json").is_file() and (res / "report_b0-s.html").is_file()
    assert (res / "report_b0-s.html").read_text() == f'<img src="{b0}/plots/summary.png">'
    assert f"](../../../{a0}/plots/summary.png)" in (rep / "transcript.md").read_text()
