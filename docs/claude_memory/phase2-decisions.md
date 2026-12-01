---
name: phase2-decisions
description: "Phase 2 (agentic loop, plan_phase2.md) author decisions and environment facts as of 2026-11-14"
metadata:
  node_type: memory
  type: project
  originSessionId: a0a5318b-dc54-4098-b783-91bf8a468b9d
  modified: 2026-11-21T07:06:40.351Z
---

Phase 2 started 2026-11-14 on branch claude/phase2-agents (off claude/phase1-tools). Working plan: D:\Users\kshimojo\.claude\plans\let-s-begin-developing-phase-steady-quail.md. Target Lab Report 4, 2026-11-29.

Author decisions 2026-11-14:
- Per-electrode removal/move of L1..L9 = 2D model switches (present_i, z_i in build_axisym.py/model_adapter); planner toggles presence, optimizer tunes z. Editor only for new elements (grids, extra electrodes, mesh changes).
- Editor edits copies of the 2D script (scripts/build_axisym.py) only; 3D .mph edits later, after a stronger computer.
- Evaluation sizing (cases x repeats x budget): decide later, after measuring per-round solve and LLM cost.
- B0 reference: my draft c3_* templates for now; author replaces before formal runs.

Environment facts: Claude CLI 2.1.325 supports --json-schema. `--bare` needs an API key (no OAuth), so headless isolation must use --system-prompt, --tools, --setting-sources, --strict-mcp-config, --no-session-persistence and a clean cwd. LangGraph is not in the .venv (Python 3.12) yet.

Progress 2026-11-14 (branch claude/phase2-agents, not pushed): plan steps 1-6 done, 171 tests pass. agents/ package: config, llm (+fake), schemas, state, validator, summaries, planner, critic, roles, graph (LangGraph + SqliteSaver per run under results/runs/<run_id>/), cli_agents (ionopt agent-run / agent-resume / trace). optimize() takes ad-hoc conf + planner bounds. scripts/check_headless.py passed (~$0.016/call on Sonnet). Next: step 7 per-electrode switches (needs author: which plates removable, z ranges, min gaps) and task 4, the first real planner call on the B0 dev3 results. B0 dev3 metrics are under spec bc7b799, current spec 0a541f2: `ionopt recheck` would rescore them.

Progress 2026-11-15 (pushed, 4416c0b): step 7 done. Author: L2-L9 + d1/d2 removable, plates movable, min gap = as built (2.23 mm), lists in constraints.electrodes (removable/movable/min_gap_mm/max_offset_mm). As built the plates are PACKED at 2.23 mm, so moves need a removed neighbour. 2D base model now lens8_axisym_v3.mph (part switches; reproduces v2 exactly). Spec has no impact threshold: the checker can't score without it, so all dev runs (B0 dev3 too) use --overrides config/dev_overrides.yaml (1000 eV/charge placeholder; also puts placeholder cfg 1 ranges in front of the planner). First Opus planner call (ionopt agent-plan): valid proposal, $0.13, 42 s. Next: editor agent (needs author scope/inventory decisions).

Author 2026-11-15 (later): max_offset_mm = rod far face 140.698 mm; impact threshold 1.6e5 m/s for Na+ (3.05 keV/charge) in spec.yaml (dev_overrides no longer sets one; tests pin 1000 eV in TEST_PINS). Editor purpose: probe HYPOTHETICAL orderable parts listed in config/inventory.yaml (author supplies it; web search for parts maybe later); it should turn dimensions into swept COMSOL parameters (e.g. mesh diameter up to 40 mm) or remove parts (no mesh). New electrodes may share LV channels. Built 2026-11-15 (a891028): variants.py + agents/editor.py + ionopt agent-edit.

Run 1 "no deflectors" (2026-11-20, uncommitted at the time): author wants the tip-E1 difference dV fixed (emission physics), here 120 V, via new `optimizer.fixed_extraction_V` (--set). Layout: Einzel on E2-E3-E4 (E2+E4 one channel), E5-E9 + d1/d2 removed, mesh variant v-demo-1-r01-e0 at 37-40 mm (B0 entries now take `bounds`). Results (2D, 100 solves each): B0 free dV + E5-E9 present 0.0958 deg; B0 same structure as agent 0.0816; agent run-1-no-deflectors 0.0788 (round 1, then 3 rounds without improvement). Every best has MCP 0.48 / eta 0.336: E1/E2 bore (r 5 mm) clips theta >= ~19 deg, and dtheta = sigma_MCP / (dr/dtheta) (detector-limited). The agent's best Einzel is nearly off (LV3 12 V, LV4 8 V). Author's layout ideas for later runs: lenses dispersed (e.g. E2, E5, E7 with moved plates), or a second identical Einzel at E7-E8-E9 on the same channels.

**Why:** these resolve the open decisions in plan_phase2.md section 13 and the design-space conflict with the 2026-11-12 "lenses removable/movable" decision ([[project-plan-v1-context]]).
**How to apply:** don't propose 3D editor work; size evaluation only after measured costs; keep B0 drafts until the author swaps them.
