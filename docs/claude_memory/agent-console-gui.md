---
name: agent-console-gui
description: "Local GUI (scripts/agent_gui.py + scripts/agent_gui/, agent_console.bat) to start/monitor/stop agent runs; built 2026-11-23, uncommitted"
metadata:
  node_type: memory
  type: project
  originSessionId: 60b4f7ef-c725-4dc2-914f-77e2ab0e9c51
  modified: 2026-11-23T22:24:41.181Z
---

Built 2026-11-23 at the author's request: a local web console (stdlib server on 127.0.0.1:8765, opens an Edge/Chrome app window; run with `agent_console.bat`). Dark black UI, green accent, no em dashes in text (author rule), text >= 14 px.

- Setup tab: chamber drop-down (cfg 1 and 3 usable, cfg 2 disabled), live SVG diagram with animated green beam, clickable plates (open "Lens hints") and mesh (toggles --require-removed screen_mesh), goal box, parameter pages behind a drop-down (voltages, positions, run limits, beam and detector, lens hints).
- Start: writes logs/<run>-goal.txt and logs/<run>-overrides.yaml (only values that differ from config, plus backend.backend=comsol|mock; the unselected chamber setup gets null ranges like config/cfg1_only.yaml), validates with ionopt load_config, then launches scripts/supervise_agent_run.py detached via WMI ([[feedback-long-runs-ram]]). Run args: --budget --rounds --round-max --no-improvement-rounds --improvement-tol [--require-removed screen_mesh] --overrides.
- Monitor tab: state from logs/<run>.status plus supervisor process scan (WMI), solves from results/runlog.sqlite, rounds/best from the run log, question answer box (restarts supervisor with --answer), Stop (taskkill tree + orphan COMSOL kill), Resume.
- Enforced: LV range (one shared range for LV1-4, config has no per-channel range), MCP front, mesh V, extraction window/fixed, cfg positions, eta_min, detector/beam values. NOT enforced: per-lens hints (keep/leave out, voltage min/max), they are appended to the goal text as soft guidance. Hard per-channel ranges would need a new config key in optimize.raw_ranges and summaries.py.
- Tested: screenshots, scripted click-through, process launch/detect/stop with a stand-in process. NOT tested: a real run started from the GUI (would cost Claude calls). Committed 2026-11-27 (69edfbb).

**Why:** the author wanted one place to pick a chamber, set ranges and a goal, and start/watch the loop.
**How to apply:** if the author reports a GUI bug, look in scripts/agent_gui.py (server, build_run) and scripts/agent_gui/app.js (diagram, pages). See [[run-overview-pages]] for the results pages it links to.
