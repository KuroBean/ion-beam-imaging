---
name: lens-assembly-mapping
description: "Real lens assembly STEP (imported as imp8 in v2 .mph): part-to-electrode mapping, profiles, placement; user doing the 3D GUI work manually (2026-11-09)"
metadata:
  node_type: memory
  type: project
  originSessionId: bbec2d34-4707-40c8-bb4b-c34bfb07aebd
  modified: 2026-11-09T09:03:29.288Z
---

The user imported "lens assembly step.step" (Onshape) into lens8newMCP_ks_v2_multi_flange_config_11_2.mph as imp8 on 2026-11-08. On 2026-11-09 they chose to do the 3D placement, selections and physics **manually in the GUI**, using my checklist, because so much of it is structural. I did not modify v2.

Mapping in beam order (CAD z of the front face; axis at CAD x=-0.5305, y=0; beam is +z in both CAD and model):
- E1 lens(2) -136.165, E2 lens(4) -124.935, E3 lens(3) -113.705, E4 lens(1) -102.475 (pitch 11.23)
- E5 accelerator(4) -91.245, E6 accel(1) -79.015, E7 accel(3) -66.785, E8 accel(2) -54.555, E9 accel(5) -42.325 (pitch 12.23). The bracket clamps E9's OD.
- Deflectors: split cylinders with r_in 5 mm. D1 = deflector(1) (-y) + (3) (+y) at z -25.46..-12.69. D2 = deflector(4) (+x) + (2) (-x) at z -12.0..+0.77.
- Hardware: Part_2 x4 (rods, 2.54 mm), Part_1 x8 (11x11x2 mm plates), 8 nuts, 8 washers.

Profiles (r in mm, z from the front face):
- Lens: 9 mm plate, OD 65, aperture r 5. Front groove r 10-15, 5 mm deep. Back lip r 12-13, 5 mm long. Identical to the old rough lens.
- Accelerator: 10 mm plate. Front recess r<15, 7 mm deep. 1 mm web with aperture r 5 at z 7-8. Back recess r<12 from z 8-10. Lip r 12-13 from z 10-15.

State on 2026-11-09 evening:
- The user re-imported "lens assembly stripped with rods.STEP" as imp8. Its parts are imp8.Imported1(k), labelled L1..L9, D1a/b, D2a/b, rods, bracket. L1 = Imported1(8), L2 = 6, L3 = 7, L4 = 9, L5 = 1, L6 = 4, L7 = 2, L8 = 5, L9 = 3.
- scripts/add_lens_voltages.py saved lens8newMCP_ks_v4_lens_voltages.mph. It adds parameters L1_v..L9_v and D1a_v..D2b_v, a wall on every electrode, a ground on the rods and bracket, and lens_gap (mov7 now uses newposz = tip_z + lens_gap).
- 2D is done: build_axisym.py -> lens8_axisym_asm.mph. The deflector pairs are inside an If node (cfg != 1 and != 2), and check_axisym_asm.py checks the model.
- With the carried-over voltages (L1 -120 V, L2-L8 -40 V, L9 0 V), only 12/999 ions reach the MCP. Most stop around L8/L9, at the step from -40 V to 0 V. The voltages need real values.
- In cfg 2 the MCP (215.9 mm) overlaps L8/L9 in both the 2D and 3D models. The user said on 2026-11-09 to treat cfg 2 as unusable for now.
- 3D v4 was meshed and solved on 2026-11-09 with scripts/run_3d_v4.py: 3.67M elements; es took 231 s and particles 209 s.
  - 2D and 3D agree in the lens region: median 0.01 V, max 3.5 V on the axis.
  - The MCP region differed by about 140 V. The cause: in v4 the holder (dom 9) and the 12 post pieces (dom 15-20, 48-53) are 304L, where they should be Ultem (3.15) and polyimide (3). With the materials fixed in a scratch copy, the agreement is back to v3 level (max 64 V).
  - The user's "dom_holder" selection (sel12) actually picks the polyimide ring (dom 6), not the holder.
  - 2026-11-09 late: the user fixed the posts, but put Ultem on the ring. scripts/fix_v4_dielectrics.py moved Ultem to the holder (dom 9) and polyimide back to the ring (dom 6), checking positions first.
  - After re-solving, 2D and 3D are consistent: on axis max 64 V and median 0.9 V, the same as the old v3 comparison. The remaining differences near the screen come from the 2D approximation of the screen cross.
  - Real voltages are deferred to the optimizer.
- **Correction from the user (2026-11-09):** the "MCP holder" is the RING (dom 6, Ultem 3.15). Dom 9 is part of the MCP, the surround of the active area (Al2O3, eps 9.4). The posts are Al2O3 9.4. The MCP plate (dom 41) is eps 1.
  - The user set this in v4 themselves. I deleted fix_v4_dielectrics.py because it had moved the Ultem onto the wrong part.
  - The 2D model mirrors these materials. The posts are left out of 2D because smearing them into a ring made the match worse.
  - R_cross was refit to 24.5 mm. 2D vs 3D on axis now: median 0.38 V, max 64 V.
- 3D mesh rebalanced in run_3d_v4.py: 3.67M -> 2.41M elements, es 214 s -> 162 s. The field is unchanged (<1 V vs the previous fine mesh).
  - The old mesh was about 30 V off near the MCP (too coarse there).
  - The particle energy error is still about +-1 eV and depends on the mesh. It decides transmission at the placeholder voltages (3D: 0..101 ions on the MCP depending on the mesh; 2D: 12).
  - The fix would be a beam-cylinder sub-domain with a volume size (structural; offered to the user).
  - 3D energy error is -0.6 eV median (v3: +0.3 eV).

User confirmed on 2026-11-09:
- The needle is at the lens end (the 4 lenses); the deflectors are at the exit. No rotation is needed.
- The gap from the tip to E1's front plane is **13.482 mm** (lens_gap), so the E1 front is at 118.482 mm in model z. The assembly ends at about 256.6 mm, so it collides with the MCP/screen in cfg 1 and cfg 2; only cfg 3 fits.
- The rods and bracket are **grounded**. E9 (the electrode next to the bracket) is insulated from it and can be powered.
- The material of the Part_1 plates is still unknown.

**Why:** the 9 lens/accelerator disks are the plan's E1..E9. The deflectors are extra and not axisymmetric.
**How to apply:** use this for the 2D update (build_axisym.py) and for the model_adapter naming (sel_e1..). The 2D update was offered but is not started yet. See [[project-plan-v1-context]], [[axisym-2d-model-status]].
