---
name: axisym-2d-model-status
description: "State of the 2D axisymmetric model and the touched-up 3D model (lens8), validated against each other as of 2026-11-06"
metadata:
  node_type: memory
  type: project
  originSessionId: 04664483-fa1f-4ae2-9f9a-d58e0ced0e29
  modified: 2026-11-07T01:59:37.814Z
---

**Current (2026-11-12):** 2D = lens8_axisym_v2.mph (build_axisym.py --out lens8_axisym_v2.mph; adds v_tip and mesh_gap). 3D = lens8newMCP_ks_v6_tip.mph (v4 -> v5 params via add_3d_params.py -> v6 v_tip via add_3d_tip.py + the user's mesh_gap GUI edit). Older notes below are history.

As of 2026-11-06:
- 2D axisymmetric model: scripts/build_axisym.py -> lens8_axisym.mph (~15 s mesh, ~7 s es, ~7 s particles).
- Touched-up 3D model: scripts/touchup_3d.py -> lens8newMCP_ks_v3_touchup.mph (original 3D .mph left untouched). Changes: MCP holder (domain 9) = Ultem eps 3.15; L_dom fixed for cfg 2; local mesh refinement on lens apertures (0.5 mm) + needle (0.15 mm) -> 2.61M elements (remesh ~3 min, es ~3 min, particles ~1.5 min on this 2-core/8 GB box); particle t_end 250 us.
- The original 3D mesh was too coarse near the axis -> noisy field -> particle tracer gained ~+13 eV spurious energy (tolerance/time-step changes did NOT fix it; local refinement did: now ~+0.3 eV).
- After touch-up, 2D vs 3D agree: MCP spot rms 2.83 vs 2.85 mm, crossover z~410 mm, arrival ~200 us.

User decisions: MCP holder is Ultem plastic; screen = fine mesh of unknown resolution, modeled as transparent -1 kV thin disc; 3D stays the "most accurate" model but avoid much finer meshes since a stronger computer may not be available.

**Why:** user wants fast 2D for iteration and 3D as reference on limited hardware.
**How to apply:** validate changes with compare_axis.py / compare_particles.py (pass 2D and 3D paths). R_cross=21 mm in 2D is a fitted stand-in for the screen cross arms. See [[mph-files-not-tracked]].
