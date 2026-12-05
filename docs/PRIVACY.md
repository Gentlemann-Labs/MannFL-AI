# Privacy model

Chat messages and recent conversation history are sent to Google Gemini for replies. They are held in the bridge process's memory until it stops; the app does not currently save chat history to disk. Review Google's current terms and pricing before sending sensitive content. The API key remains in the Python process and should never be shared.

The FL Studio controller responds to local MIDI status requests with scripting API version, playback state, channel count and mixer-track count. The app keeps the latest response in memory and displays it through the local status endpoint while fresh. It does not send project titles or this snapshot to Gemini. MIDI messages are not authenticated; local applications with access to the ports can imitate a response. The FL integration cannot modify projects.

The app does not scan project folders or upload project files, MIDI or plugin state. Audio is captured from a selected Windows output and sent to Gemini when the user requests listening; the captured output can include other applications. Do not expose the local bridge to a network.

## Reference and audio prototype

When requested, the app reads a limited snapshot from the open project. Saved snapshots reside in `%LOCALAPPDATA%\MannFLAI\references.json`. The armed recorder buffers up to 30 seconds of the selected Windows output in memory during reported FL playback. Choosing Analyze sends buffered audio, question and selected reference to Gemini. The output may include other applications. Stop and Clear controls are available. The app does not save audio clips or analysis replies as reference attachments. See REFERENCE_AND_AUDIO.md.
