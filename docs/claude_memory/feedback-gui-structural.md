---
name: feedback-gui-structural
description: The user prefers to make structural 3D COMSOL geometry changes themselves in the GUI; I script parameter-level edits and give checklists
metadata:
  type: feedback
---

For structural 3D geometry edits (moving or parameterizing imported parts, the screen mesh/cross/posts), give the user a precise checklist and let them do the edit in the GUI. Examples: the lens assembly placement (2026-11-09) and the 3D mesh_gap (2026-11-12, saved in place in v6).

I may script non-structural edits into a NEW .mph file: adding parameters, rebinding node values, swapping a Ground for a Potential (add_3d_params.py, add_3d_tip.py). Always check tags, labels and values before changing anything, and never overwrite a .mph.

After the user makes a GUI edit, verify it: run introspect_models.py and measure part positions with MinSurface/MaxSurface. Don't assume the edit went as planned.

**Why:** the user knows which physical parts move together, and they asked to be told whenever a structural change is easier in the GUI.
**How to apply:** at each task, flag any GUI-type structural change up front. See [[project-plan-v1-context]].
