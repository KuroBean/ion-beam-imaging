---
name: emission-calibration
description: User's phenomenological emission model (20 deg HWHM at the extractor) and the 2026-11-10 finding that it is unreachable at E_ion = 1 eV; awaiting user decision
metadata:
  type: project
---

The user's emission model (2026-11-10): just in front of the extractor (L1), the beam should look Gaussian-like in polar angle, 40 deg FWHM (20 deg HWHM of dI/dOmega). They asked to calibrate the initial transverse velocity in 2D, then apply it to the 3D pbeam1.

The tooling is done: scripts/calibrate_emission.py (map2d / fit / check3d / apply3d) and src/ionopt/emission.py. Commit 3df42b3.

Finding:
- At E_ion = 1 eV with L1 at -120 V, the ions reach about 114 eV at L1. The maximum extractor angle is then 10.3 deg, so the target is unreachable.
- It needs roughly 15-40 eV of initial energy (40 eV: launch HWHM 34 deg gives 19.9 deg).
- Only the ratio of voltage to energy matters, so the calibration is tied to the extraction voltages.
- The 2D map transfers to 3D within about 3% per ion.
- COMSOL's Gaussian beam: the slope std per axis is 0.611 x xmp, with heavier tails than a true Gaussian.

apply3d was NOT run; v6 does not exist. The user must choose between: a higher initial energy, a curved/extended emitter, the 20 deg defined at launch, or calibrating at chosen voltages.

**Decision 2026-11-10:** for now use option 3. The 20 deg HWHM applies at LAUNCH (spec.launch.hwhm_deg 20, theta_max 50, unchanged), not at L1. The user will revisit after discussing with the lab.

**Why:** the angle compression comes from the physics, not from the tooling.
**How to apply:** don't write v6 or change spec.launch until the user decides. This ties into the task 10 YAML discussion ([[project-plan-v1-context]]).
