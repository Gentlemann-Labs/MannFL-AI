# Privacy model

The project aims to be local-first.

## Current prototype

The Phase 1 script only prints a startup message. It does not read project content or send data anywhere.

## Future features

Before implementing any feature that reads project files, MIDI, audio, plugin state, or screen contents, the project must document:

- Exactly what data is accessed.
- Where it is processed.
- Whether it leaves the computer.
- Which AI provider receives it, if any.
- How the user can opt out.
- How temporary data and logs are stored and deleted.

No automatic cloud upload should be assumed or enabled by default.
