---
name: run-overview-pages
description: "Where the user browses agent-run results — results/index.html, per-run report/index.html, results/best/ (built by scripts/runs_index.py)"
metadata:
  node_type: memory
  type: project
  originSessionId: f37cf065-c002-43bd-b117-5de95898f20d
  modified: 2026-11-23T21:51:37.776Z
---

Added 2026-11-23 because the user found it hard to see what each run/round tested and where the best results were.
results/ is organized by generated pages only; job folders stay flat as results/<job_id> (code looks them up by that path).

- `results/index.html`: all real runs (run-*), goal, best, layout, links; B0/standalone study reports; dev runs collapsed
- `results/runs/<run>/report/index.html` + `rounds.png`: per round what was tried / why / result / critic / figure
- `results/best/`: best figures per run, readable names, + README.md
- Built by `scripts/runs_index.py` (`--study-reports` fills missing report_<study>.html); `agent_run_report.py` calls it,
  and the supervisor runs agent_run_report when a run finishes.

**How to apply:** after a run finished by hand (no supervisor), run `python scripts/agent_run_report.py <run>`.
Point the user to these pages when they ask about results. Related: [[feedback-long-runs-ram]], [[phase2-decisions]]
