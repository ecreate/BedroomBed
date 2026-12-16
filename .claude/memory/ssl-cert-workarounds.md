---
name: ssl-cert-workarounds
description: "User's machine fails SSL verification for git/uv/winget-msstore; use Windows cert store workarounds"
metadata:
  node_type: memory
  type: reference
  originSessionId: d85fa16c-54bf-4389-b95b-ec5d7fb694ef
  modified: 2026-12-16T18:19:13.557Z
---

On this machine (Windows 11) network tools fail with "unable to get local issuer certificate" unless they use the Windows certificate store (likely SSL inspection by antivirus/proxy).

- git: `http.sslBackend schannel` (set in BedroomBed repo local config)
- uv/uvx: env `UV_SYSTEM_CERTS=1` (UV_NATIVE_TLS is deprecated)
- winget: msstore source fails; use `--source winget`
- uvx installed via winget at `C:\Users\ecrea\AppData\Local\Microsoft\WinGet\Packages\astral-sh.uv_Microsoft.Winget.Source_8wekyb3d8bbwe\uvx.exe` (not in Links dir)

Related: [[blender-mcp-setup]]
