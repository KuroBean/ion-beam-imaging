# Emission picture in run 1: check and small follow-ups

## Context
The user asked which emission picture the best run of run 1 used. They want the default to be few-eV ions with 20 deg HWHM at the meniscus, and they expected that picture to give a much narrower beam.

Findings (read-only, best job 751625c8, `results/<job>/config_snapshot.yaml`, `ions_launch.csv`, `ions_derived.csv`):
- It **is** the meniscus picture: `spec.launch.emission_angle_at: meniscus`, E0 2 eV, HWHM 20 deg, preaccel on. Every run-1 job used it (same spec).
- The beam **is** narrower at launch. With dV = 120 V the emitter field compresses angles about 3.3x: meniscus 20 deg -> 6.0 deg at launch, 50 deg -> 14.2 deg. KE0 = 2 eV + 78.7 eV of pre-acceleration = 80.7 eV.
- theta in the score, r(theta) and the weights is the **meniscus** angle. Weights are Gaussian(HWHM 20) x sin(theta), so the emitted weight peaks at meniscus 16-18 deg and half of it lies above ~19 deg.
- MCP-reaching ions are meniscus 0-18 deg (launch <= 5.4 deg, landing r <= 17.9 mm). From 20 deg (launch 6.0 deg) on, ions hit the bores of E4, E3, E2 and, above 38 deg, E1. The critic's "E1/E2 bore" is right only for the wider angles.
- **Correction to my earlier summary:** the 48% MCP cutoff is not forced by the bore. It is set by `eta_min`. eta = MCP fraction x 0.7 mesh transmission = 0.48 x 0.7 = 0.336. Cutting one more angle step (18 deg, weight 0.073) gives 0.285 < 0.3, which is infeasible. The optimizer clips as many angles as eta_min allows, because fewer accepted angles means a larger dr/dtheta on the fixed 20 mm MCP, which means a smaller dtheta. All three bests sit at exactly this point. eta_min is 0.3 in the working copy (the user lowered it from the committed 0.4); at 0.4, the bests would have to accept meniscus angles up to about 22 deg.

## Steps (small, optional)
1. **Code default = meniscus.** `src/ionopt/config.py:152` has `emission_angle_at: Literal["launch", "meniscus"] = "launch"`; spec.yaml overrides it, so behaviour is already meniscus. Change the default to "meniscus" so a spec without the key can't silently fall back. Check `tests/test_launch.py` (the only test that names it) and pin "launch" there where it relies on the old default.
2. **Tell the agents what theta means.** In `src/ionopt/agents/summaries.py` (~line 110, the launch line), add: theta in all metrics is the angle at the meniscus; launch angles are compressed by the emitter field (give the angle map of the best job: e.g. 20 -> 6.0 deg at dV 120 V); and the eta_min cutoff (with mesh transmission) sets how many angles are kept. This stops the critic and planner from reading the clipping as a bore limit.
3. Commit together with the run-1 changes (fixed extraction voltage, B0 bounds, configs) on `claude/phase2-agents`, if the user wants that.

## Verification
- `pytest -q` (203 now) after the default change.
- `ionopt agent-plan --prompt-only` (no LLM, no solves) with the run-1 overrides; read the new launch line in `planner_prompt.md`.
- `config-check` still reports emission_angle_at meniscus.
