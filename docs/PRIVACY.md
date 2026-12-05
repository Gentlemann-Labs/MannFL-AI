# Privacy model

## Current prototype

Chat messages and recent conversation history are sent to Google Gemini for replies. They are held in the bridge process's memory until it stops; the app does not currently save chat history to disk. Review Google's current terms and pricing before sending sensitive content. The API key remains in the Python process and should never be shared.

The FL Studio controller script attempts to send a read-only snapshot to the local bridge at 127.0.0.1:8765: FL version, project title when available, playback state, channel count, mixer track count and scripting API version. The latest snapshot is held in memory and is available to local status endpoints while fresh. It is not automatically included in Gemini chat requests. The heartbeat is not authenticated, so another local process can send a test heartbeat; a connected status alone is not proof of the sender's identity.

The app does not scan project folders or upload project files, MIDI, audio or plugin state. Do not expose the local bridge to a network. Future features that access or transmit additional content must explain what is accessed, where it is processed, and obtain appropriate user consent.
