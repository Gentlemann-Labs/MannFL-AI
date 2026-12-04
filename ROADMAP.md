# Roadmap

## 0.3.1 — Local AI runtime
- [x] Remove OpenAI SDK and cloud API dependency.
- [x] Add local Ollama chat adapter over loopback HTTP.
- [x] Use configurable local model (default `qwen3:4b`).
- [x] Report local runtime/model availability distinctly.
- [ ] Add UI model picker and runtime health check.
- [ ] Add friendly model-download/setup wizard.

## 0.4 — Windows floating desktop sidebar
- [x] Initial desktop webview launcher.
- [ ] Installer, tray controls, always-on-top and window positioning.
- [ ] Graceful runtime startup/shutdown and Ollama health indicator.

## 0.5 — FL Studio connection and read-only context
- [ ] Verified local handshake and capability manifest.
- [ ] Read supported transport, tempo, time-signature, channel and Playlist metadata.
- [ ] Show source and freshness of every context field.

## 0.6 — MIDI and music intelligence
- [ ] MIDI parse/generate/export and preview.
- [ ] Chord, scale, rhythm and phrase analysis.
- [ ] Verified MIDI write-back.

## 0.7 — Sound and plugin control
- [ ] Native instrument/effect adapters.
- [ ] Plugin parameter discovery and read/write where exposed.
- [ ] Third-party adapters tested individually.

## 0.8 — Playlist, automation and mixing
- [ ] Song-section/bar map.
- [ ] Supported Playlist clip operations.
- [ ] Supported automation and mixer operations.
- [ ] Preview, approval, execution and state verification.

## 1.0 — AI co-producer beta
- [ ] End-to-end planning and verified execution.
- [ ] User-configurable approval policy.
- [ ] Action logs, snapshots and recovery workflow.

## Product principles
- Local-first inference by default; no cloud inference unless separately and explicitly opted into in a future release.
- No silent edits or arbitrary model-generated code execution.
- Capability discovery before DAW actions.
- No claim of success without verification from FL Studio.
