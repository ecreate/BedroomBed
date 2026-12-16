---
name: blender-mcp-setup
description: BedroomBed project models a bed in Blender live via blender-mcp server (user wants to watch changes live); setup done and verified
metadata:
  node_type: memory
  type: project
  originSessionId: d85fa16c-54bf-4389-b95b-ec5d7fb694ef
  modified: 2026-12-16T18:31:20.275Z
---

User chose to model the bed via the blender-mcp MCP server (live, visible changes in the open Blender window) rather than headless bpy scripts (decided 2026-12-16, after I explained scripts are more repeatable/diffable).

Setup status (verified 2026-12-16): Blender 5.3.1 shows "Connected on localhost:9876", addon version 2.9.
- Blender 4.2, 5.0 and 5.3.1 installed; user works in **5.3**. Addon installed for 5.0 and 5.3 via `uvx mcp-for-blender install-addon --addons-dir "<Roaming>\Blender Foundation\Blender\5.3\scripts\addons"` (default target without --addons-dir was 5.0)
- MCP server registered in Claude Code local scope (this project) as `blender` (uvx blender-mcp, env UV_SYSTEM_CERTS=1)
- Blender side each session: sidebar (N) → vertical tab "MCP for Blender" (bottom) → Start MCP Server / Connect. Blender must stay open.
- Panel extras (asset libraries, AI generation, cloud render) left off; Poly Haven may be enabled later for free wood/fabric textures.

**Next step:** user still has to give bed specs — mattress size (e.g. 160×200), style (wooden frame / upholstered / platform), headboard (yes/no, type), purpose (visualization only vs. build plan with cut list). Then build live in Blender.

**How to apply:** if blender tools are missing, Claude Code needs a restart; if they fail to connect, check Blender is open with the server started. See [[ssl-cert-workarounds]].
