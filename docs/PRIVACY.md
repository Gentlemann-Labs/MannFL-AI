# Privacy model

Chat messages and recent conversation history are sent to Google Gemini for replies. They are held in the bridge process's memory until it stops; the app does not currently save chat history to disk. Review Google's current terms and pricing before sending sensitive content. The API key remains in the Python process and should never be shared.

The FL Studio controller responds to local MIDI status requests with scripting API version, playback state, channel count and mixer-track count. The app keeps the latest response in memory and displays it through the local status endpoint while fresh. It does not send project titles or this snapshot to Gemini. MIDI messages are not authenticated; local applications with access to the ports can imitate a response. The FL integration cannot modify projects.

The app does not scan project folders or upload project files, MIDI, audio or plugin state. Do not expose the local bridge to a network. Future features that access or transmit additional content must explain what is accessed, where it is processed, and obtain appropriate user consent.
