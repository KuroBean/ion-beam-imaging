# Phase 2 kickoff: review of plan_phase2.md + first implementation steps

## Context
Phase 1 (tasks 1-11) is done on `claude/phase1-tools`: config/YAML, Mock + in-process COMSOL backends,
checker, plots/summary.png, SQLite run log, Optuna optimizer (`optimize.optimize`, `SearchSpace`),
B0 (`baseline.run_baseline`), report. plan_phase2.md adds planner / critic / editor agents, a
deterministic validator, and a LangGraph loop, with LLM calls through headless `claude -p`
(Enterprise seat, no API key). Target: Lab Report 4, Nov 29 (15 days).

## Verdict on the plan
Sound overall: code owns control flow and budget, agents only emit schema-checked JSON, the
fake LLM + MockBackend makes the whole loop testable offline, and the A1/A2 ablations are clean.
Gaps found while checking it against the code and environment:

1. **`--bare` is not usable.** CLI 2.1.325 (>= 2.1.205, so `--json-schema` is fine) documents that
   `--bare` accepts only ANTHROPIC_API_KEY / apiKeyHelper, never OAuth. Isolation instead =
   `--system-prompt` (replace default), `--tools` (explicit per role), `--setting-sources` limited,
   `--strict-mcp-config`, `--no-session-persistence`, and a clean per-call cwd under
   results/runs/<run_id>/calls/<call_id>/ (also avoids this project's auto-memory). Task 1 must
   verify by asking the headless model what context it sees.
2. **optimize() only accepts a b0_configs `config_id` and full constraint ranges.** The planner
   needs (a) ad-hoc configurations and (b) narrowed bounds. Add `optimize(..., conf=ConfigurationDef,
   bounds=...)` and `SearchSpace.narrow(bounds)` (intersect with constraint ranges, keep the
   extraction / no-mirror rules). Validator enforces a minimum bound width so "bounds" can't become
   hand-picked values.
3. **Study per round + warm start** is unspecified. Proposal: one Optuna study per round
   (study_id = `<run_id>-r<round>`), warm-started (existing `initial=`) with the best prior trials of
   the same configuration that fall inside the new bounds. Warm-start trials count against budget.
4. **Design space conflict.** Memory (author 2026-11-12): L1..L9 may be removed or moved
   individually. Section 4 still treats the stack as fixed (lens_gap only). Needs a decision (Q1).
5. **Compute vs deadline.** 2D trial ~23 s, serial (one COMSOL, 8 GB). Section 10 as written
   (4 methods x N cases x 5 repeats) at 200 solves/run is ~1.3 h/run -> 3 cases = ~80 h. Needs
   sizing (Q3). Long COMSOL loops must run in the author's terminal (my background runs get reaped).
6. **Spec prerequisite:** `impact_threshold_*` are still null in spec.yaml; checker frac_fast depends
   on them. Either fix them or record "threshold off" in run metadata for Phase 2 dev runs.
7. **LangGraph is not installed** (venv Python 3.12). Add `langgraph`, `langgraph-checkpoint-sqlite`
   as an optional extra `[agents]`; the human-approval node uses `interrupt()` + resume from the
   SQLite checkpointer, which matches `ionopt approve <edit_id>`.
8. Minor: claims the critic can't test with available plots must be "untestable", not "contradicted"
   (put in critic prompt); critic gets image Read via `--tools Read` + cwd/--add-dir = best job's
   result folder only; pin full model IDs (e.g. claude-opus-5-5) in config/agents.yaml.

## Author decisions (2026-11-14)
- Per-electrode removal/move: implemented as **2D model switches** (present_i, z_i for L1..L9 in
  build_axisym.py / model_adapter), so the planner toggles presence like wiring and the optimizer
  tunes z inside bounds. Section 4 of plan_phase2.md gets updated accordingly; the editor is kept
  for genuinely new elements (grids, extra electrodes, mesh changes).
- Editor: **2D script edits only** (copy of scripts/build_axisym.py per edit under
  results/edits/<edit_id>/). 3D .mph edits come later with a stronger computer.
- Evaluation sizing: **decide later**, after measuring real per-round solve and LLM cost.
- B0 reference: **draft c3_* templates for now**; the author replaces them before formal runs.

## Implementation order (first slice, this session onward)
Branch `claude/phase2-agents` from `claude/phase1-tools` (not yet merged to main); commit
plan_phase2.md there.

1. `pyproject` extra `[agents]`; `config/agents.yaml` + pydantic `AgentsConfig` in config.py.
2. `agents/llm.py: run_claude()` (flags above, schema from pydantic, retry with validation error,
   returns output + session_id/duration/cost) and `llm_fake.py` (scripted JSON files). Headless
   checks script `scripts/check_headless.py` (author runs it; measures context leakage + cost).
3. `agents/schemas.py` (PlannerProposal, CriticVerdict, EditRequest, EditResult), `state.py`
   (LoopState), `validator.py` reusing `electrodes.check_structure`, `used_lv_channels`,
   `SearchSpace.from_config` (for fit/extraction/no-mirror errors) + tests.
4. optimize.py: `conf`/`bounds` arguments + `SearchSpace.narrow`; tests on MockBackend.
5. `runlog.py`: `agent_calls` + `agent_rounds` tables.
6. `graph.py` skeleton with fake agents on MockBackend: rounds, budget, stop conditions,
   checkpoint/resume; `ionopt agent-run`, `ionopt trace`.
7. Per-electrode switches: constraints.yaml `electrodes.stack` gets per-part `removable` and z
   range (author fills values); ConfigurationDef gains `present`; SearchSpace adds z_i variables
   with no-overlap / min-gap ordering; 2D build_axisym.py + model_adapter set presence/z
   (one COMSOL-marked test, bit-identical to current model when all present at nominal z).
   Schemas from step 3 include `present` from the start so nothing is reworked.
8. Then plan tasks 4-9 (real planner on stored B0 results, critic + planted failures, 2D loop,
   B1/A1, editor, held-out runs).

Reuse: `jobs.build_job`, `checker.check`, `plots.make_plots`, `runlog.RunLog`,
`baseline.study_report`, `report.build_report`, `config.load_config(overrides=...)` for held-out
case spec overrides.

## Verification
- `pytest` (no COMSOL): validator unit tests; graph tests with llm_fake + MockBackend covering
  each stop condition, invalid-proposal retry, editor reject path, resume from checkpoint.
- Author runs `scripts/check_headless.py`: `claude -p` works from Python on the seat, structured
  output validates, no CLAUDE.md/memory leakage, cost per call.
- One real planner call on stored B0 dev2 results, prompt + output inspected by the author.
- First 2D COMSOL loop (small budget) run in the author's terminal; `ionopt trace` export reviewed.
