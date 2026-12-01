---
name: mph-files-not-tracked
description: COMSOL .mph models are deliberately excluded from the GitHub repo (no LFS) — user may revisit
metadata:
  node_type: memory
  type: project
  originSessionId: 04f1b9a9-1f20-41fc-949a-4803877c527f
  modified: 2026-10-29T04:01:52.816Z
---

Repo KuroBean/ion-beam-imaging (public — switched from private on 2026-10-28) ignores `*.mph` files; user chose not to use Git LFS as of 2026-10-28 but said they "may change later". Models are ~360–410 MB each.

**Why:** Exceeds GitHub's 100 MB limit; LFS quota (10 GB on Free/Pro) fills fast since every re-save stores a full copy.
**How to apply:** Don't commit .mph files or set up LFS unless the user asks; if they do, remind them of the per-save storage cost. gh CLI is a portable install at `D:\Users\kshimojo\AppData\Local\Programs\gh\bin\gh.exe` (no winget on this Windows Server).
