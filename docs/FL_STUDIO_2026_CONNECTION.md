# MannFL AI — FL Studio 2026 read-only connection

The controller script attempts one heartbeat on startup and then retries from `OnIdle` at most once every two seconds. Image-Line describes `OnIdle` as occurring from time to time, without a fixed frequency. A heartbeat expires after eight seconds; intermittent idle callbacks can therefore result in a disconnected status. Successful sustained operation in FL Studio 2026 remains to be verified.

## Install the diagnostic script

1. Close FL Studio. Find its User data folder under Options > File settings.
2. Back up your existing `Settings\\Hardware\\MannFLAI\\device_MannFLAI.py`, especially if it contains diagnostic changes not in this repository.
3. Copy the repository's `integrations/fl-studio/MannFLAI` folder to `Settings\\Hardware`, replacing the script after making the backup.
4. Start the latest MannFL AI desktop app from the updated repository: `py -m pip install -e ".[desktop]"` and then `py -m mannfl_ai.desktop`.
5. Start FL Studio. In Options > MIDI settings, enable your existing MannFL AI virtual input and select `MannFL AI (user)` as its controller type. Leave unrelated controller assignments unchanged.
6. Open View > Script output and use the Script tab. The script reports whether the startup heartbeat was accepted and whether `OnIdle` was observed. Connection failures include the failing stage and error; repeated identical failures are limited to one message per 30 seconds. Metadata warnings are printed once per field.
7. Open `http://127.0.0.1:8765/api/v1/fl/status`. Check that `connected` remains `true` and `last_seen_seconds_ago` repeatedly falls back near zero over at least 30 seconds. The desktop indicator also refreshes every three seconds. A single accepted startup heartbeat is not evidence of a sustained connection.

If the startup heartbeat succeeds but the `OnIdle callback received` message never appears, preserve the Script output and investigate callback dispatch. If connection fails, record the stage and error. A status created by a manual POST does not demonstrate that FL Studio sent it. Share diagnostic messages without project names, API keys or other private data.

The snapshot includes a project title when available, FL version, playback state, channel count, mixer track count and scripting API version. It stays on the local bridge and is not included in AI requests. A local process can imitate a heartbeat; this is not an authenticated identity check. This integration cannot modify projects, generate or insert MIDI, control plugins, or inspect Playlist clips.

Reference: [Image-Line MIDI Scripting Device API](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/midi_scripting.htm).
