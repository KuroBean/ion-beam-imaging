---
name: cfg1-mcp-on-rods
description: "Author's cfg 1 (tube alone) geometry rules 2026-11-22 — MCP rides on the tie rods behind the stack; mesh/plates removable; how it is implemented"
metadata:
  node_type: memory
  type: project
  originSessionId: 29fe5980-d45b-4146-a40e-7443b8bede0c
  modified: 2026-11-23T19:56:59.466Z
---

Author 2026-11-22, for a long agent run (~700 solves) in cfg 1:
- MCP is the LAST part on the tie rods (rails): face anywhere from behind the last stack part (or behind the screen mesh it carries) to rod end - 10 mm. Rods end 140.698 mm behind E1 front (electrodes.max_offset_mm) -> z_mcp - lens_gap <= 130.698.
- lens_gap upper bound = whatever avoids collisions; I kept [10, 53.0] (rods inside the tube, end at most at the output flange face, model z 298.704 = 193.704 from the tip). As built the rods end 39.52 mm before the flange face.
- Deflectors don't exist in cfg 1; plates and the screen mesh may be deleted to make room; any gap without a mesh is fine if nothing collides (min_gap_mm 2.23 used to the MCP surround / mesh hub).
- mesh_gap for cfg 1 not given by the author: I used cfg 3's [12.7, 52.7] — confirm if it matters.

Implementation: chamber_setups.1.mcp_rod_margin_mm = 10; electrodes.REAR profiles + rear_reach; SearchSpace samples z_mcp, then u_mesh_gap (dependent), then lens_gap >= z_mcp - 130.698. config/cfg1_only.yaml nulls cfg 3 so the planner can only pick cfg 1. Test pins for the old fixed-MCP cfg 1 live in tests/conftest.py CFG1_PINS (removed from dev_overrides).
Hardware note: rods/bracket are not in the 2D model; in the real assembly the rods run past an MCP placed this way only if the MCP mounts on them (author's picture).

Run 3 (run-3-cfg1, 2026-11-22/23, 700 solves, eta_min 0.6, extraction 120-300 V, goal logs/run-3-cfg1-goal.txt, ~$7.8): best 0.143 deg at eta 0.607 (round 9, critic accepted), job bdf3ffdb: tip+E1 only (LV1 206, E1 -47), E2-E9 removed, wide-mesh variant v-demo-1-r01-e0 (opening 36.7, HV4 -15, gap 29.4), MCP -2969 V at z 160.6, lens_gap 36.2; r(theta) linear 0-32 deg onto ~16.6 mm, impact 3.18 keV (just over 3.05). No-mesh cfg 1 layouts and the author's plate-shield idea scored 0.22-0.43 (MCP field = uncontrolled lens; plates clip at the 5 mm bores). Machine slept 7 h mid-run (one solve lost as timeout); supervisor worked.

Follow-ups 2026-11-23: fill study c1-fill20 (optional constraint min_r_max_mm 19): cfg 1 with mesh 0.1275 deg (job 209b8f03, 32 deg onto 19.3 mm, at the rod limit and mesh opening 39.4/40). c3-fill20: cfg 3 with mesh cannot fill at eta 0.6 (32 deg rays hit the mesh frame or E1 bore). Run 4 (run-4-cfg1-nomesh, 400 solves, --require-removed screen_mesh): its critic found GHOST rays (wide angles slip between plates, land inside the image) inflating eta -> checker fix (eta = main image only, spec.tolerances.max_ghost_frac 0.01, commit after 167731a). Rechecked bests (2D): cfg 1 no mesh 0.116 deg (job 4c435520, run 4 r03, E1 +132 / Einzel E2,E4 -197 E3 +261, tip +270, MCP -3393 at 160.7, lens_gap 30.3); cfg 3 no mesh 0.0915 (job bfa3f741, run 2 r09); run 2's old 0.0879 is infeasible (main-image eta 0.551). Agent run summary.json "best" fields predate the fix.

**Why:** the author wants cfg 1 runs where the stack and MCP share the rails.
**How to apply:** see [[phase2-decisions]], [[lens-assembly-mapping]]; launch cfg-1 runs with --overrides config/cfg1_only.yaml.
