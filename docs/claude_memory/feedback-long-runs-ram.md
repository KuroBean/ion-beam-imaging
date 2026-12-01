---
name: feedback-long-runs-ram
description: "Long COMSOL runs (baseline-b0, agent-run): launch detached with the supervisor; auto-restart and auto-approve edits; escalate only big decisions or critical errors"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 3836d2e1-f272-4026-a5e5-02c4e943e292
  modified: 2026-11-22T11:35:20.334Z
---

The user closes VS Code before long COMSOL runs; VS Code's RAM use (and Claude Code's process reaper) killed earlier background runs (2026-11-13, 2026-11-20).

Current practice (author 2026-11-22, run 3): launch long agent runs with scripts/supervise_agent_run.py, detached from Claude Code via WMI (Invoke-CimMethod Win32_Process Create, CurrentDirectory = repo), so the reaper can't kill it. The supervisor restarts the run after a crash (agent-resume, orphan COMSOL servers killed), auto-approves editor variants (author: "accept any editor changes"), and stops only on a planner question (status QUESTION) or when restarts make no progress (CRITICAL). Status: logs/<run>.status, logs/<run>-supervisor.log, ionopt output logs/<run>.log, approvals logs/<run>-approved-edits.log. Run it as automatically as possible; escalate to the user only for a big decision or a critical error. Minor planner questions I may answer myself (restart the supervisor with --answer "...").

Superseded (2026-11-20): "if killed, don't retry, hand over the command".

CLI gotcha: --overrides/--set go AFTER the subcommand (`ionopt baseline-b0 --overrides ... --set ...`).

**Why:** user 2026-11-22: "accept any editor changes if made and restart the simulation as needed if it gets stopped from resource shortage ... run it automatically as much as possible and escalate it to me only when theres a big decision to be made or a critical error".
**How to apply:** any multi-hour COMSOL run. See [[project-plan-v1-context]] (8 GB machine), [[cfg1-mcp-on-rods]].
