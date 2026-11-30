---
name: git-branch-workflow
description: Push only to my own branch on the GitHub repo; the user reviews and merges into main manually
metadata:
  node_type: memory
  type: feedback
  originSessionId: bbec2d34-4707-40c8-bb4b-c34bfb07aebd
  modified: 2026-11-08T20:29:49.723Z
---

Back up work by committing and pushing to my own branch on the project's GitHub repo (KuroBean/ion-beam-imaging). Never push to main or merge into it. The user checks the work by hand and merges into main themselves.

**Why:** the user keeps versioned records of the work and tests each version before accepting it.
**How to apply:** do all work on a claude/* branch (currently claude/phase2-agents), commit at logical milestones, and push to that branch. Still never commit .mph files ([[mph-files-not-tracked]]). The repo is public, but the user approved committing CAD (STEP) and Java model exports (2026-11-08).
