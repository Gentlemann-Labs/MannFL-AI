# FL Studio 2026: read-only MIDI connection

This prototype replaces the socket-based controller handshake. On this installation FL Studio's scripting runtime failed to create a socket. The companion now sends a small MIDI status request and the controller answers on a separate virtual MIDI port. No project-changing operations are implemented. This connection must still be verified on the user's Windows/FL Studio setup.

## Setup

1. Keep FL Studio closed while changing its controller script. In loopMIDI, create or confirm two separate ports named exactly:
   - `MannFL AI Virtual Port` (companion → FL Studio; reuse the existing port)
   - `MannFL AI Return` (FL Studio → companion; create this second port)
2. Copy the repository's `integrations/fl-studio/MannFLAI/device_MannFLAI.py` into the FL Studio user-data folder's `Settings\Hardware\MannFLAI` folder, replacing the previous script.
3. From the repository root, install or update the desktop dependencies with Python 3.13: `py -3.13 -m pip install -e ".[desktop]"`. Start the companion with the same Python: `py -3.13 -m mannfl_ai.desktop`. Keep loopMIDI and the companion running. The pygame-ce/PortMidi backend has a Windows 64-bit wheel for Python 3.13; the MIDI connection remains unverified on the target machine.
4. Open FL Studio > Options > MIDI settings. On the **input** list, select `MannFL AI Virtual Port`, enable it, choose `MannFL AI (user)`, and set an unused port number (for example 10). Do not change unrelated controllers.
5. On the **output** list, select `MannFL AI Return` and set its port number to the **same number** (for example 10). This links the script's output to the return port. Do not enable `MannFL AI Return` as an FL input or route the request port as an FL output; each port has one direction here.
6. Open View > Script output > Script. Reload the script after adjusting MIDI settings if needed. Look for `linked output assigned: True` and `companion MIDI request received`.
7. Open `http://127.0.0.1:8765/api/v1/fl/status` and refresh for at least 30 seconds. `connected` should stay true and `last_seen_seconds_ago` should repeatedly return near zero. The app indicator also updates. One response alone is not proof of a sustained connection.

## Troubleshooting

- `MIDI connection unavailable`: read `detail` on the status endpoint. Verify both loopMIDI ports exist, are named as above, loopMIDI is running, and dependencies installed. Close other apps that may hold the companion-side ports.
- `linked output assigned: False`: check both port numbers match and reload the script. The controller must be assigned to the request input.
- No `companion MIDI request received`: ensure the companion is running, the input is enabled, and it is the request port. The companion sends a request every three seconds; the test does not depend on `OnIdle` or transport playback.
- A request is received but status remains disconnected: check the output assignment and any `MIDI response failed` message. SysEx routing and Windows MIDI port access require real-device verification.
- Restart the companion after changing port names. Defaults can be changed with the process environment variables `MANNFL_MIDI_REQUEST_PORT` and `MANNFL_MIDI_RESPONSE_PORT` before starting the app.

## Data and scope

The response includes the scripting API version, playback state, channel count and mixer-track count. It does not include project titles or transmit project data to Gemini. The companion checks the response prefix and request identifier, and expires status after eight seconds; this is not cryptographic authentication. Other local applications with MIDI access could imitate a response. No project or DAW changes are performed.

Reference: https://www.image-line.com/fl-studio-learning/fl-studio-online-manual/html/midi_scripting.htm (Device module and MIDI callbacks).
