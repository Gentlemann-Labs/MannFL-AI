# MannFL AI

**An open-source AI music-production companion for FL Studio and music creators.**

Built under **Gentlemann Labs**.

MannFL AI explores practical ways to connect AI assistance with a digital audio workstation (DAW): project-aware guidance, MIDI workflows, music analysis, and producer-friendly tools.

> **Project status: early prototype / experimental.** The repository currently contains documentation and a Phase 1 FL Studio controller-script discovery test. Full project parsing, AI chat, MIDI generation, and write-back are planned—not implemented yet.

## Why this project?

Music software is powerful, but learning production can be difficult. Producers often need to move between tutorials, documentation, plugins, MIDI editors, and troubleshooting tools.

Our goal is to make an assistant that can help answer questions in context:

- Explain the active production workflow and FL Studio concepts.
- Help reason about melodies, chords, rhythms, arrangement, and sound design.
- Analyse MIDI and exported audio when the user chooses to provide them.
- Suggest patterns and variations, with the producer approving changes.
- Keep the producer in control: no silent edits, destructive actions, or surprise uploads.

## Current capabilities

- [x] Initial architecture and contribution documentation.
- [x] Phase 1 custom FL Studio MIDI-controller script for discovery/load testing.
- [ ] Local companion application and project-context bridge.
- [ ] Read-only project analysis.
- [ ] MIDI import/export and pattern-generation tools.
- [ ] Optional OpenAI-powered assistant.
- [ ] Producer-approved actions inside the DAW.

See [ROADMAP.md](ROADMAP.md) for milestones.

## Quick start: Phase 1 FL Studio script

**Requirements:** Windows and FL Studio with its MIDI Controller scripting support. This is a script-discovery test, not a full AI integration.

1. Download or clone this repository.
2. Find your FL Studio user data directory from **Options → File settings**.
3. Copy `integrations/fl-studio/MannFLAI` into the `Settings/Hardware` directory inside that user data folder.
4. The resulting path should look like:

   ```text
   <FL Studio user data>/Settings/Hardware/MannFLAI/device_MannFLAI.py
   ```

5. Restart FL Studio.
6. Open **Options → MIDI settings**.
7. Select an available MIDI input and inspect its **Controller type** list for `MannFL AI (Phase 1 Test) (user)`.
8. Select it only if you intend to use this test script for that input. Record the existing controller selection first so you can restore it.
9. Open **View → Script output** and check whether the script initialises.

If you do not have a MIDI input device, do not create a fake device or change unrelated settings. The next milestone will provide a separate local companion bridge.

### What this test does

It verifies that FL Studio can discover and initialise a user controller script. It does **not** read project tracks, inspect plugins, connect to an AI model, generate MIDI, or modify a song.

The script runs inside FL Studio's embedded scripting environment. Your separately installed Python is intended for the future companion application, not this initial controller script.

## Planned architecture

```text
FL Studio
   │
   │ supported controller / MIDI / file workflows
   ▼
Local companion bridge
   │
   ├── Project-context adapter
   ├── MIDI and audio analysis
   ├── Producer approval layer
   └── Optional AI provider
           │
           ▼
     Assistant interface
```

The exact integration boundary will be validated against the FL Studio version and official Image-Line documentation. We will not assume the controller scripting API exposes the complete internal project model.

## Privacy and safety principles

- Local-first by default.
- No project, audio, MIDI, or personal data is uploaded without an explicit user action.
- API keys must be stored outside source control (for example, environment variables or a local ignored `.env` file).
- Read-only analysis comes before project write-back.
- Any future action that changes a project must be previewable and require producer approval.
- Never run downloaded scripts or plugins without reviewing their source.

See [SECURITY.md](SECURITY.md).

## Contributing

Music producers, musicians, audio engineers, Python developers, AI builders, and documentation contributors are welcome.

Start with [CONTRIBUTING.md](CONTRIBUTING.md). You do not need to be an expert producer or developer to contribute useful feedback.

## License

This project is licensed under the [MIT License](LICENSE).

## Disclaimer

MannFL AI is an independent community project. It is not affiliated with, endorsed by, or sponsored by Image-Line or OpenAI. FL Studio is a product and trademark of Image-Line. OpenAI and its products are trademarks of OpenAI. Third-party names are used only to describe compatibility or integrations.
