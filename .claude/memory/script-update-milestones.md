---
name: script-update-milestones
description: How scripts/build_bed.py and the .blend stay in sync — changes are now made in the script and the scene is rebuilt from it
metadata:
  node_type: memory
  type: feedback
  originSessionId: 7540a996-b175-4f82-bea1-8e61f0027d0f
  modified: 2026-12-17T19:09:35.714Z
---

First rule (2026-12-17): the user decided to keep scripts/build_bed.py but bring it up to date only at milestones, together with a push.

Actual practice since 2026-12-17 (the user was told and asked about it): Claude makes each change in the script and rebuilds the live .blend from it, so the script is always current and a push only commits it. Before rebuilding, Claude reads which objects are hidden and hides them again afterwards.

**Why:** most changes are parametric (leg position, clearance, brackets), and changing the script avoids doing the work twice. The script also produces the cut list and the stability, visibility and clearance report.

**How to apply:** a rebuild overwrites manual edits in Blender. Before rebuilding, check whether the user changed something by hand (compare the scene with the script, headless with --factory-startup if needed) and carry those changes into the script first. Annotations (bpy.data.annotations) survive a rebuild. Related: [[bed-design-spec]], [[blender-mcp-setup]].
