# Reference projects and audio clips (prototype)

This is the first working reference workflow. It is a read-only prototype; testing in the target FL Studio installation and with an actual Gemini audio model is required.

## Install / update

1. Copy the changed files into the repository and install from its root: `py -3.13 -m pip install -e ".[desktop]"`.
2. Close FL Studio and replace its installed `Settings\Hardware\MannFLAI\device_MannFLAI.py` with `integrations\fl-studio\MannFLAI\device_MannFLAI.py` from the updated repository. The original MIDI port configuration stays the same.
3. Start the app with `py -3.13 -m mannfl_ai.desktop`; start FL Studio and open the reference project. Wait until the connection is green.

## Capture and save

Use **Preview current project** to request a snapshot, or enter a name and use **Save current project as reference**. Saving requests a fresh snapshot and stores it under `%LOCALAPPDATA%\MannFLAI\references.json`, outside the repository. Snapshots contain project title, tempo, counts, up to eight channel names / exposed instrument names, and up to six pattern names. Data can be missing or further truncated to fit one MIDI message. Plugin parameter values, full playlist, MIDI notes, files, and actual audio are not captured. The snapshot reflects the project at capture time and may become stale. The library currently supports up to 100 entries; there is no in-app delete yet.

## Listening and analysis

Select a saved reference and/or a short WAV or MP3 (maximum 4 MB), enter a question, and click **Analyze with Gemini**. That action sends the selected reference, question, and clip to Google. The reference and/or clip are sent only for that analysis; clips and replies are not saved in the reference library. Pick a model supporting audio input in your Gemini project and verify account quota and cost. Model availability and responses vary. The app uses inline requests and does not yet support large audio, Google file uploads, live listening, local loudness/stereo measurements, or saved audio attachments. This is not model training.

## Troubleshooting

- A timeout when capturing: verify the new FL controller script is installed and reloaded, the MIDI connection is active, and check Script output for snapshot errors.
- Blank fields: the FL API may not expose a field or the bounded snapshot may truncate it. Do not assume absent entries are absent in the project.
- Gemini error: verify API key, audio-model support, quota, clip size and network; no real Gemini calls are covered by the simulated tests.
- To remove saved references for now, close the app and edit or delete `%LOCALAPPDATA%\MannFLAI\references.json` after keeping any references you want.

Gemini is a cloud service. The app cannot guarantee that its qualitative comments or inferred plugin purposes are correct. Verify important conclusions against FL Studio and trusted audio tools.
