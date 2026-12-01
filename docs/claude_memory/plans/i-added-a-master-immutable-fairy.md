# Reconcile plan_v1.md with existing work; sequence electrode replacement vs Phase 1

## Context
plan_v1.md (repo root) is the master plan: Phase 1 = deterministic tools (config, launch,
wiring, backends, worker, checker, plots, run log, optimizer) + baseline B0. Before this, we
built: a code-generated 2D axisymmetric model (scripts/build_axisym.py -> lens8_axisym.mph),
a touched-up 3D reference (scripts/touchup_3d.py -> lens8newMCP_ks_v3_touchup.mph), and
validated them against each other (MCP spot rms 2.83 vs 2.85 mm, crossover ~410 mm).
The user also wants to replace the rough lens electrodes with the real part (STEP of one
disk; all 9 electrodes are that same part). User confirmed: mesh mounts on the MCP holder
with an **adjustable offset** (not fully independent as plan_v1 assumes); the MCP plate is 40 mm in
diameter; the first test species is NaCl solution (Na+), not arginine.

## Verdict
The plan makes sense, and the existing work fits it well. Phase 1 tasks 1–7 need no COMSOL.
Tasks 8–10 depend on the electrode rework, which the plan already lists as an open item (§15:
"add the 9 disk electrodes"). Swapping in the real part is part of that same job.

## What already lines up
- cfg 1/2/3 semantics match exactly (param `cfg` lowercase, not `CFG`).
- §1 fidelity strategy: done. The 2D model is fast (~30 s total) and matches 3D.
- §3 Python: verified. Python 3.12, mph 1.4.0, jpype1 1.5.2 (must stay <1.6 for COMSOL 5.5's Java 8).
- §8 "release from data file": verified for 2D (`ReleaseFromDataFile`, columns r z vr vz,
  `InitialVelocity=FromFile`, start r=1e-6 mm). Still needs checking in 3D (3D uses ParticleBeam).
- 2D lessons the adapter must keep: axis wall = Bounce (the default Freeze stops ions at the crossover);
  the mesh is an interior boundary, so it is transparent; conductors are excluded domains, so ions freeze on them.
- §9.6 energy-conservation check already exists informally (logs/energy.log: 2D error ~0.35 eV;
  the coarse 3D mesh gave ~+13 eV, which local refinement fixed).
- §13 task 8 (introspection) is largely done for the current models (inspect.log,
  boundary_table.csv, domain_table.csv), but it must be redone after the electrode rework.

## Mismatches to resolve (plan edits or model edits)
1. **Electrodes**: models have 2 stepped "lens" electrodes (lens1 at z=110 mm, pitch 11.23,
   OD 65, aperture 10, plus lip), with params V_lens1/V_lens2. The plan needs 9 identical disks with
   use_e_k / z_e_k / v_e_k. -> electrode rework (below).
2. **Mesh**: the model has the mesh at mcp_z−12.7 mm, an 11 mm opening (plan: 10 mm), and a −1 kV cross/hub
   (2D stand-in: R_cross = 21 mm, fitted). It is not "plane + frame with 10 mm opening". Plan edits:
   replace z_mesh with `mesh_gap_mm` (offset from the MCP, adjustable range in constraints.yaml);
   confirm the opening diameter; describe the frame as cross + hub; note that the 3D cross arms aren't axisymmetric.
3. **z_mcp**: in the model, mcp_z is derived and fixed at the sphere centre for cfg 2/3; only cfg 1
   uses z_mcp_c1. The plan treats it as free in every setup. -> constraints.yaml ranges per setup (may be
   a fixed value for cfg 2/3), and a z_mcp param in the models if it really moves.
4. **Tip voltage**: the needle is grounded in both models; the plan needs v_tip on an LV channel. -> add a param.
5. **Coordinates**: the plan puts the origin at the tip apex; the models use the chamber frame (tip_z = 105 mm).
   -> model_adapter converts (z_model = z_plan + tip_z); record this in comsol_api_notes.md.
6. **Species (user decision 2026-11-08)**: first experiments use **NaCl salt solutions**, not
   arginine/peptides. Models use m_ion = 1.7e-24 kg (~1024 Da), and the plan uses 175.1 Da. Both change:
   - spec.launch.mass_Da -> 22.99 (Na+); threshold_species_mass_Da -> heaviest species of
     interest (TBD: bare Na+ vs clusters such as Na2Cl+ ~81 Da or hydrated Na+).
   - Paths depend only on KE/q, so the mass only changes timing. Na+ arrives ~6.7x faster than at
     1024 Da (~200 us -> ~30 us), so particle t_end can shrink. t_end comes from config, not a hard-coded value.
   - The charge sign comes from config (Cl− would flip every polarity). Code must not assume q > 0.
   - A lighter ion may trigger the MCP at a lower front voltage. impact_threshold and the mcp_front_V range
     stay TBD until the user's literature review on the velocity threshold. Peptides (175 Da+) come later
     as a config change.
   - Initial energy is still E0 TBD, dE 2 eV (plan values).
7. **MCP size (user decision)**: the physical plate is **40 mm diameter**. The models already use this
   (MCP plate r = 20 mm). Change plan_v1's 42 mm to 40 mm everywhere: spec.detector diameter, mock
   R_mcp, checker on_mcp_active, and the circle drawn on plots. The MCP front face in both models stays r = 20 mm,
   and the 2D/3D mesh refinement on that face covers the full 40 mm.
8. **MCP back**: modeled at −5 kV with front −10 kV (5 kV across the MCP is unusual). Set it from the
   constraints offset instead, as the plan intends.
9. **Naming (§8)**: the models use std1/std2, geom1_lens1_bnd, and numeric selections (sel3...). The 2D model is
   script-built, so build_axisym.py can **emit the §8 names directly** (no GUI work). Only 3D needs renaming.
10. **Exports (§8)**: the plan wants GUI export nodes. compare_particles.py already gets per-particle data
    via MPh evaluate. Recommend the adapter use evaluate() and drop the GUI export-node requirement.
11. **Hard-coded paths**: comsol_session.py hard-codes COMSOL_ROOT and MODEL_FILE. Move them to paths.yaml.
12. **Layout**: the plan nests code under `ionopt/`, with models in `models/`; the repo has scripts/, data/, logs/ at
    root and .mph files (0.05–1.2 GB) at root. Recommend: package at repo root (src/ionopt, config/,
    tests/); keep scripts/ as legacy/model-building tools; models/ gitignored, with paths.yaml pointing there.
13. **3D run time**: refined 3D ≈ 3 min mesh + 3 min es + 1.5 min particles ≈ 8 min (plan says ~5).
    touchup_3d.py uses **numeric domain/boundary IDs** (asserts 1521 boundaries), so any geometry change
    breaks it. Rewrite the refinement on named selections.
14. **Optuna GP sampler** needs torch + scipy (heavy on 8 GB). TPE is the fallback, as the plan says.

## Recommendation on the electrode replacement
Don't hold up Phase 1 for it, but finish it before task 8.
- Tasks 1–7 (config, launch, electrodes.py, mock/queue backends, checker, runlog/plots,
  optimizer on the mock) don't touch COMSOL or the geometry. Start them now.
- In parallel: the electrode rework, done once, combining "real part" with "9 parametric electrodes":
  - 3D: import the one-disk STEP once; create 9 placements (Move/Copy by z_e_k) inside If/EndIf on
    use_e_k; named selections sel_e1..sel_e9; v_e_k potentials; mesh refinement on named
    apertures (replaces the numeric-ID touch-up); mesh offset param `mesh_gap`; tip on v_tip.
  - 2D: an r–z polygon of the disk profile (axisymmetric idealization of the STEP, same as for the chambers),
    9 copies driven by z_e_k/use_e_k in build_axisym.py, emitting the §8 names.
  - Re-validate 2D vs 3D (compare_axis.py / compare_particles.py) on 1–2 settings. This becomes
    the start of task 10.
- Reason: the current 2D/3D agreement holds only for the 2-lens geometry. Building the adapter (task 9) on
  that geometry would mean doing it twice.
- Needed from user: the STEP file, mounting hardware (rods/spacers, materials), the min gap, and the e1 range.

## Proposed sequence
1. Save project memory: plan_v1 context, plus the decisions above (adjustable mesh offset, STEP of one
   disk ×9, MCP plate 40 mm, NaCl/Na+ first with peptides later, velocity threshold pending literature review). Update plan_v1.md with the edits
   in "Mismatches" (with user review; the plan says to ask before changing spec/constraints).
2. Phase 1 tasks 1–7 as written (pure Python + tests). Add deps: pydantic, pyyaml, optuna, pytest,
   scipy, pandas (jpype1 stays pinned <1.6).
3. Electrode rework, in parallel (needs the STEP from the user).
4. Tasks 8–12 on the reworked models.

## Verification
- Tasks 1–7: `pytest` (non-COMSOL tests), `ionopt config-check` lists TBD keys, optimizer finds
  the mock's known optimum.
- Electrode rework: 2D vs 3D compare scripts on identical settings (axis V, spot rms, crossover z,
  energy error <~0.5 eV), before and after, so we can see the shift between rough and real electrodes.
