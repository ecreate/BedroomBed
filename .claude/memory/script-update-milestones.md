---
name: script-update-milestones
description: "Update scripts/build_bed.py only at milestones, together with a push, not after every model change"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 7540a996-b175-4f82-bea1-8e61f0027d0f
  modified: 2026-12-17T18:38:12.437Z
---

On 2026-12-17 the user decided: keep scripts/build_bed.py, but bring it up to date with the current .blend only at milestones, together with a push. Do not update it after every change in Blender. Between milestones the latest numbered .blend is the source of truth.

**Why:** the user designs mostly by hand in Blender, so syncing the script after each change was double work. The script is still worth keeping for parametric variants, the cut list and the stability, visibility and clearance report, and as a clean rebuild and diff history.

**How to apply:** when the user asks to push or merge, first sync the script with the live .blend and check it headless (blender -b --factory-startup, compare object bounds). Otherwise edit only the .blend. Related: [[bed-design-spec]], [[blender-mcp-setup]].
