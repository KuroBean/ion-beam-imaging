---
name: status-2026-11-30-machine-move
description: "Latest state 2026-11-30: runs 5a/5b/7 done, Lab Report 4 drafted, machine may be reset; memory mirrored in repo docs/claude_memory/"
metadata:
  node_type: memory
  type: project
  originSessionId: 23a218d8-7f5a-4dc0-9747-38f83c58f732
  modified: 2026-11-30T20:12:58.757Z
---

State on 2026-11-30 (this build machine may be reset/replaced soon):
- Memory + plan files are mirrored in the repo at `docs/claude_memory/` (plans in `docs/claude_memory/plans/`), branch claude/phase2-agents. On a new machine, copy `docs/claude_memory/*.md` into the new Claude memory dir to restore them.
- Runs done (all 2D, eta_min 0.85, no screen mesh, 500 solves per arm): run 5a cfg 3 (lab PC) B0 0.457 vs agent 0.151 deg; run 5b cfg 1 B0 14.54 vs agent 0.259; run 7 cfg 3, 10 LV channels, cold-start agent: B0 0.291 (job 5c41409a) vs agent 0.132 (job f42d7e3a, round 14), finished 2026-11-29 20:05. Run "6" (AWS handoff, logs/run-6-aws-handoff-prompt.md) became run 5b. A repeat of run 7 on the lab PC is exported in exports/run7-pc/.
- Lab Report 4 (due 2026-11-29) drafted: `writings and reports/Lab_Report_4.docx`, `Lab_Report_4_demo.pptx`, figures + build scripts in `lab4_figs/`. Full handoff with numbers, open items and rebuild steps: `writings and reports/Lab_Report_4_handoff.md`.
- Agent console GUI is now committed (backup commit 69edfbb on claude/run5b-cfg1, merged into main via PR #2 path).
- NOT in git (lost on reset unless the user copies them): all *.mph models (~9 GB; current 2D lens8_axisym_v3.mph, 3D lens8newMCP_ks_v6_tip.mph), `results/` (runlog.sqlite 38 MB, job folders, run reports; also packed in results.zip 4.7 GB), `.venv` (rebuild from requirements-frozen.txt).

**Why:** the user asked on 2026-11-30 to make sure everything is somewhere Claude can access before the machine is reset.
**How to apply:** on a new machine, first check whether the .mph files and results/ were restored; if not, ask the user where they put them. Next steps are open (E1 of LR4: 3D verification on a stronger computer, more runs). See [[phase2-decisions]], [[run-5b-cfg1]], [[run-overview-pages]].
