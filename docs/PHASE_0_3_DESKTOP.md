# Phase 0.3: Windows floating desktop sidebar

## Purpose
Run MannFL AI in its own Windows desktop window so the user does not need to open a browser tab manually. This is a floating companion window beside FL Studio, not a docked panel inside FL Studio.

## Requirements
- Windows 10/11
- Python 3.10+
- Existing MannFL AI API key setup (optional for opening the UI; required for OpenAI replies)

## Install / update
From the repository root in Command Prompt:
```powershell
py -m pip install -e ".[desktop]"
```

## Launch
```powershell
py -m mannfl_ai.desktop
```
Or use the installed command:
```powershell
mannfl-ai-desktop
```

The desktop process starts the local HTTP server on 127.0.0.1:8765 and opens the UI in a native webview window. Close the desktop window to stop the local server.

If port 8765 is already occupied by a separately running MannFL AI server, stop that process first with Ctrl+C. Do not expose the server on your network.

## Current limitations
- This is a floating desktop window, not a docked FL Studio sidebar.
- Always-on-top, system tray, auto-start, installer and window-position persistence are not included yet.
- It still uses the existing web dashboard internally.
- FL Studio is not connected; no live project inspection, MIDI/Playlist editing, automation, mixer or plugin control is implemented in this milestone.
