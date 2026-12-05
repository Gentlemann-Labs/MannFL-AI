# MannFL AI — FL Studio 2026 connection (Phase 2.1)

This update adds a read-only heartbeat between the local MannFL AI bridge and an
Image-Line MIDI Controller Script. It is designed against Image-Line's documented
MIDI Scripting Device API. Runtime compatibility must be confirmed in your FL
Studio 2026 installation.

## Install
1. Close FL Studio.
2. Find the FL Studio User data folder (Options > File settings in FL Studio).
3. Open `Settings\Hardware`.
4. Copy the included `MannFLAI` folder there. Final path:
   `...\Settings\Hardware\MannFLAI\device_MannFLAI.py`
5. Start MannFL AI first: `py -m mannfl_ai.desktop`
6. Start FL Studio.
7. Open Options > MIDI settings. In an unused controller input row choose
   `MannFL AI (user)`. Do not alter existing controller assignments.
8. Open View > Script output. Check the Script tab for a successful load message.

## Verify
Open `http://127.0.0.1:8765/api/v1/fl/status` and
`http://127.0.0.1:8765/api/v1/context`.
A successful heartbeat shows `connected: true`, FL version, project title (if
available), playback state, channel count and mixer track count. Connection
expires after 8 seconds without a heartbeat.

## Scope and safety
This phase only proves the local connection and sends a limited read-only
snapshot. It does not inspect Playlist clip positions, generate/insert MIDI,
edit clips, change plugins, alter mixer values, or modify project files.
No arbitrary Gemini-generated code is executed. Later phases add typed,
validated commands and bounded autonomous execution.
