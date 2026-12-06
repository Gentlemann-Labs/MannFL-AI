# Reference projects and audio clips (prototype)

This is the first working reference workflow. It is a read-only prototype; testing in the target FL Studio installation and with an actual Gemini audio model is required.

## Install / update

1. Copy the changed files into the repository and install from its root: `py -3.13 -m pip install -e ".[desktop]"`.
2. Close FL Studio and replace its installed `Settings\Hardware\MannFLAI\device_MannFLAI.py` with `integrations\fl-studio\MannFLAI\device_MannFLAI.py` from the updated repository. The original MIDI port configuration stays the same.
3. Start the app with `py -3.13 -m mannfl_ai.desktop`; start FL Studio and open the reference project. Wait until the connection is green.

## Capture and save

Use **Preview current project** to request a snapshot, or enter a name and use **Save current project as reference**. Saving requests a fresh snapshot and stores it under `%LOCALAPPDATA%\MannFLAI\references.json`, outside the repository. The snapshot attempts to enumerate up to 512 channels, 512 patterns, 128 Mixer tracks (including the Master) and 512 Playlist tracks, with small MIDI pages to avoid oversized messages. The scan can take time. Per-section `coverage` reports the returned count, reported total and any reason for a partial scan. It is an enumeration count only; fields may be unavailable, names can be shortened, mixer slot checks cover the first 10 slots, and the Mixer Current utility track is excluded. Some FL versions may not expose a Playlist track count.

The scan includes available channel names/instrument names and routing, mixer names/volume/pan/effect names, Playlist track names/mute states, pattern names, project title and tempo. Plugin parameter values, full Playlist clip positions, MIDI notes, source files and actual audio are not included. Since the snapshot is assembled over time, project changes during a scan may make the result inconsistent. Gemini can see saved details only when that reference is selected for analysis. The library currently supports up to 100 entries; there is no in-app delete yet.

## Listening to the active output (experimental)

Install or update with `py -3.13 -m pip install -e ".[desktop]"`. Select the Windows output matching FL Studio ASIO's output and arm the recorder. The app buffers up to 30 seconds while FL Studio is playing. Click **Analyze recorded audio** to send the buffered audio and selected reference to Gemini. No manual export is needed. Windows loopback includes all applications using that output, not just FL Studio. Test with your exact output and audio driver; exclusive-mode paths may not be capturable. The audio is not stored as a file.

The current desktop dashboard runs separately; experimental VST3 window source is included but has not been built or tested. The reference is a bounded snapshot, and plugin settings and individual stems are not read. Model support and quota must be validated using the user's account. The backend has not been tested on the user's Windows machine. Buffered audio is sent to Google's API when Analyze is pressed.

## Troubleshooting

- A timeout when capturing: verify the new FL controller script is installed and reloaded, the MIDI connection is active, and check Script output for snapshot errors.
- Blank fields: the FL API may not expose a field or the bounded snapshot may truncate it. Do not assume absent entries are absent in the project.
- Gemini error: verify API key, audio-model support, quota and network; no real Gemini calls are covered by the simulated tests.
- Silence: play the project and ensure the selected Windows output matches the output shown in FL Studio ASIO panel. Other apps on that output will also be captured.
- To remove saved references for now, close the app and edit or delete `%LOCALAPPDATA%\MannFLAI\references.json` after keeping any references you want.

Gemini is a cloud service. The app cannot guarantee that its qualitative comments or inferred plugin purposes are correct. Verify important conclusions against FL Studio and trusted audio tools.
