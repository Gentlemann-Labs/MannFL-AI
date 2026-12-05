# MannFL AI — Session Handoff

Date: 2026-12-05
Repository: Gentlemann-Labs/MannFL-AI
Branch: main

## Current objective
Establish a reliable local connection between FL Studio 2026 and the MannFL AI desktop server through Image-Line MIDI scripting.

## Environment
- Windows 11; FL Studio 2026, All Plugins Edition.
- FL Studio and MannFL AI run on the same laptop.
- Virtual MIDI input: MannFL AI Virtual Port (loopMIDI).
- FL Studio MIDI scripting version reported by Script Output: 45.
- Script path: C:\Users\kshlk\Documents\Image-Line\FL Studio\Settings\Hardware\MannFLAI\device_MannFLAI.py
- Local server: 127.0.0.1:8765.

## Confirmed working
1. FL Studio discovers the custom script.
2. The loopMIDI virtual input is available in FL Studio MIDI Settings.
3. The MannFL AI controller is selected and the input is enabled.
4. Script Output confirms OnInit() runs; messages observed include "MannFL AI connection script loaded" and "MannFL AI: INIT WORKING".
5. A manual PowerShell POST to /api/v1/fl/heartbeat succeeded with {"status":"connected","received":true}.
6. The server expects source="MannFLAI_FLStudio" and the field script_api_version.
7. Status endpoint: http://127.0.0.1:8765/api/v1/fl/status.

## Current blocker
The actual FL Studio script has not established a sustained heartbeat.

Observed status after the manual PowerShell test aged out:
```json
{
  "connected": false,
  "last_seen_seconds_ago": 618.2,
  "integration": "Image-Line MIDI scripting (read-only handshake)",
  "data": null
}
```
The PowerShell test proves the server route accepts the expected payload, but does not prove FL Studio is sending it.

## Callback diagnostics attempted
- A script containing only OnInit() prints its initialization message.
- A periodic OnIdle() diagnostic produced no visible repeated message.
- An OnMidiMsg() diagnostic produced no visible message during the user's keyboard test. Computer keyboard typing is not equivalent to incoming MIDI events, so this test is inconclusive.
- OnRefresh() and OnUpdateBeatIndicator() diagnostics produced no visible messages during the attempted tests.
- FL Studio playback itself works.
- Script Output window and tabs (Script, Interpreter, Debugging log) are visible; user confirmed they were checking the Script tab.

## Important code history
The earlier heartbeat script used a TCP socket to POST JSON to the local server, with a 0.15-second timeout. Exceptions were initially swallowed by except Exception: pass. This was changed to print the exception and later to read/print the HTTP response. A syntax error occurred during a manual edit; the full script was then replaced with a syntactically valid version.

The last diagnostic script discussed used:
```python
#name=MannFL AI

def OnInit():
    print("MannFL AI: INIT WORKING")

def OnUpdateBeatIndicator(value):
    print("MannFL AI: BEAT CALLBACK", value)
```
The user has paused further changes. Do not assume the later suggested OnProjectLoad() test was applied.

## Next engineering steps
1. Stop asking the user to try callbacks one by one.
2. Verify callback names, signatures, and invocation behavior against official Image-Line MIDI scripting documentation for scripting API version 45.
3. Inspect the exact currently committed server route and current integration script in the repository before preparing another patch.
4. Add deterministic diagnostics for callback invocation, socket creation/connect, HTTP status and response body, and exceptions.
5. Do not swallow exceptions. Keep socket timeouts bounded and close sockets safely (prefer try/finally).
6. Once sustained heartbeat works, verify /api/v1/fl/status reports connected=true and includes FL Studio data.
7. Keep this integration read-only until the handshake is stable.

## Safety and scope
- Never ask the user to share API keys or secrets.
- Do not claim connected until the status endpoint confirms a fresh heartbeat from FL Studio.
- This handshake does not enable MIDI generation, Playlist editing, plugin control, or project modification.
- Preserve compatibility goal: use documented public Image-Line APIs, version/capability checks, and graceful feature gating rather than internal APIs.
