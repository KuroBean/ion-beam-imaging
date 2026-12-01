# Organize runs and result images: run index pages + best-results gallery

## Context
The user finds it hard to see, per agent run, what was tested in each round and what came out, and to find the best results. All the information exists but is scattered:
- `results/<32-hex job_id>/` — ~3,250 flat job folders (one COMSOL solve each: `metrics.json`, `job.json`, `plots/summary.png`, `trajectories.png`, `r_theta.png`, ...). No run/round in the folder name.
- `results/runs/<run_id>/` — per agent run: `summary.json` (best job + config), `trace.md` (round table: score/eta/critic, but **no "what was tried"**), `calls/rNN_planner_0/output.json` (diagnosis, configuration, rationale, claims), `calls/rNN_critic_0/output.json` (verdict, failure modes), `report/transcript.md` (everything, ~200 KB).
- `results/report_<study>.html` — per-study trial tables; only exist for run 2 rounds, B0, fill20. Run 3 and run 4 have none; run 4 has no transcript either.
- `results/runlog.sqlite` — tables `agent_runs`, `agent_rounds` (record_json), `agent_calls`, `jobs` (study_id), `metrics`.
- Dev/demo runs (`demo-*`, `dev-plan-1`, `edit-trial-*`, `*-prompt-check`) sit alongside real runs.

Results stays git-ignored; nothing is moved (code resolves jobs as `results/<job_id>`). We add generated pages and a copy folder only.

## Reading guide for now (also goes into the final summary to the user)
Per run, in this order:
1. `logs/<run>-goal.txt` — what the run was asked to test (author goal).
2. `results/runs/<run>/summary.json` — best job, score, eta, configuration, stop reason.
3. `results/runs/<run>/trace.md` — one-line-per-round table (score/eta/critic), plus cost.
4. `results/runs/<run>/report/transcript.md` — per round: planner's plan & rationale, critic's verdict, best-run figure. Skim the `## Round N` headings.
5. Best job figures: `results/<best_job_id>/plots/summary.png` (+ `trajectories.png`, `r_theta.png`, `dtheta.png`, `fates.png`).
Ignore: `checkpoints.sqlite`, `trace.json`, `calls/*/prompt_0.md|response_0.json|schema.json|system.md` (raw agent I/O).

## Implementation

### 1. New script `scripts/runs_index.py`
`python scripts/runs_index.py [--runs run-3-cfg1 ...] [--all]` (default: every run in `agent_runs`). Reads only runlog.sqlite, call folders, job folders, `logs/<run>-goal.txt`. Writes:

**a) Per-run page `results/runs/<run>/report/index.html`**
- Header: run id, dates, stop reason, solves, cost; goal (first paragraph of goal text, full text in a `<details>`); key overrides (eta_min, extraction range) from `run_config.json`.
- Best result card: score, eta, round, structure, big `summary.png`, links to job folder plots.
- Score-vs-round plot (`report/rounds.png`, matplotlib, reuse palette constants from `scripts/agent_run_report.py`): score per round, feasible/infeasible marker, running best line, eta on a second panel.
- Round table, one row per round:
  - round, action, diagnosis (parametric/structural)
  - **What was tried**: compact structure string — present electrodes (complement of `removed`), wiring, moved parts, variant id, mesh kept/removed, z_mcp bounds — reuse `fmt_conf`/`fmt_bounds` from `scripts/agent_run_report.py`.
  - **Why**: first 1–2 sentences of planner `rationale` (full text in `<details>`, plus claims).
  - **Result**: score, eta, feasible, solves; ★ if new run best.
  - **Critic**: verdict + first `observed_failure_modes` entry (rest in `<details>`), claim check statuses (✓/✗ per claim).
  - Thumbnail of the round's best job `plots/summary.png` linking to the job folder and to `results/report_<study>.html` when present.
- Rounds sorted by number; client-side sort by score (reuse `SORT_JS`/`CSS` from `src/ionopt/report.py`).

**b) Cross-run page `results/index.html`**
- Section "Agent runs" (real runs only: `run-*` excluding `*-prompt-check`): one row per run — goal one-liner, chamber cfg, eta_min, best score/eta, best structure, round count/solves, thumbnail, link to the run page. Newest first.
- Section "Baselines & standalone studies": link list to existing `report_b0_*.html`, `report_c1-fill20.html`, `report_c3-fill20.html`, etc. (glob `results/report_*.html`, grouped by prefix).
- Collapsed section "Dev / demo runs".
- Short "what each file is" legend (the reading guide above).

**c) Best gallery `results/best/`**
- For each real run: copy best job's `summary.png`, `trajectories.png`, `r_theta.png`, `dtheta.png`, `fates.png` as `<run>_r<NN>_<score>deg_<plot>.png`, plus `<run>_best.json` (job id, round, score, eta, configuration, voltages/channels from `job.json`).
- `results/best/README.md` table pointing to them.

### 2. Missing per-round study reports
For rounds whose `results/report_<study>.html` is missing (runs 3, 4), call `ionopt.baseline.study_report(cfg, study_id)` (`src/ionopt/baseline.py`) behind a `--study-reports` flag so the round table links resolve. Also run `scripts/agent_run_report.py run-4-cfg1-nomesh` so run 4 gets its transcript (uses `config/cfg1_only.yaml` override as recorded in `run_config.json`).

### 3. Hook into the run flow
At the end of `scripts/agent_run_report.py` `main()` (already called after each run), call the runs_index builder for that run + rebuild `results/index.html`, so future runs stay organized automatically. Supervisor (`scripts/supervise_agent_run.py`) needs no change if it already calls agent_run_report; check and add if not.

### 4. Memory
Add a memory note: where the run index lives and that `results/` is organized via generated index pages (no folder moves).

## Files
- New: `scripts/runs_index.py`
- Edit: `scripts/agent_run_report.py` (call index builder at end; maybe factor `fmt_conf`/`fmt_bounds` for import)
- Reused: `src/ionopt/report.py` (CSS, SORT_JS), `src/ionopt/baseline.py::study_report`, `src/ionopt/runlog.py` schema
- Generated (git-ignored): `results/index.html`, `results/runs/<run>/report/index.html`, `results/runs/<run>/report/rounds.png`, `results/best/*`

## Verification
1. `python scripts/runs_index.py --all --study-reports` runs clean.
2. Open `results/index.html` from disk: runs 1–4 listed with correct best (run 3: 0.143 deg, eta 0.607, round 9, job bdf3ffdb…; run 4: 0.121 deg, round 2, job 5467567c…), matching `summary.json`.
3. Open `results/runs/run-3-cfg1/report/index.html`: 18 rows, scores match `trace.md`, thumbnails load, links to job folders and `report_run-3-cfg1-rNN.html` work.
4. `results/best/` contains files for runs 1–4; spot-check one against its job folder.
5. Existing tests: `pytest -q` still passes (no src behavior change).
6. Commit script changes to `claude/phase2-agents` (results/ stays untracked); user reviews and merges.
