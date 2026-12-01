---
name: run-5b-cfg1
description: Run 5b (cfg 1, no mesh, eta_min 0.85, B0 vs agent) launched 2026-11-23 22:24 on the 8 GB 2-core PC, branch claude/run5b-cfg1
metadata:
  type: project
---

Run id run-5b-c1-nomesh-eta85 (user's handoff called it run 6; renamed 5b, counterpart of run 5 = cfg 3 on the other PC, commit 328408e).
Files: config/exp_c1_nomesh_eta85.yaml, B0 entry c1_asbuilt_einzel_nomesh, logs/run-5b-c1-nomesh-eta85-goal.txt (clean goal, no lessons).
Launched 22:24 via WMI + scripts/supervise_agent_run.py: B0 500 solves (tag run5b) then agent (budget 500, rounds 50, no-improvement 12, tol 0.002, --require-removed screen_mesh).
Sampler: TPE (no torch here). Free vars: LV1-4, HV1, z_mcp, lens_gap. Solves ~30 s each after ~90 s COMSOL start.
powercfg sleep settings could NOT be changed (no permission) - run 3 lost 7 h to sleep; watch for it. Close VS Code (RAM 8 GB).
Report at end: highest eta reached by each method and best score near it. See [[long-runs-ram]] [[cfg1-mcp-on-rods]].
**Why:** tests how much the agent loop beats B0 at high collection.
**How to apply:** don't touch run 5 files; push 5b work only to claude/run5b-cfg1.

**Result (finished 2026-11-24 08:37, 12 rounds):** B0 best 14.54 deg (280/500 feasible, eta 0.924); agent best 0.259 deg at eta 0.867 (round 5, critic accepted; tip+E2/E3/E4 Einzel, E1 grounded, E5-E9 removed). Max eta: B0 0.975 (infeasible), agent 1.0 (score 549). Critic accepted 3/12 rounds (2, 3, 5), disputed 9. 2D only, no 3D promotion. Pushed on claude/run5b-cfg1 (user merges).
