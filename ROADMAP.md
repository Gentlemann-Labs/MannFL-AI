# MannFL AI Roadmap

## 0.4 — Gemini cloud desktop companion
- [x] Google Gemini cloud chat adapter.
- [x] Windows floating desktop companion.
- [x] Local-only companion bridge.

## 0.5 / Phase 2.1 — FL Studio connection
- [x] Local FL Studio heartbeat endpoint.
- [x] MIDI Controller Script handshake.
- [x] Read-only metadata snapshot and connection expiry.
- [ ] Validate script load and heartbeat in user's FL Studio 2026 installation.
- [ ] Add desktop connection indicator.

## Phase 2.2 — Project intelligence
- [ ] Read supported Playlist track metadata and arrangement markers.
- [ ] Read supported pattern/channel metadata.
- [ ] Add context source, freshness and snapshots.

## Phase 2.3 — MIDI engine
- [ ] Generate structured MIDI notes.
- [ ] Preview/export MIDI and verify insertion into FL Studio.

## Phase 2.4 — Playlist engine
- [ ] Map supported Playlist tracks, clips and bar positions.
- [ ] Add non-destructive create/move/duplicate operations where verified.
- [ ] Add preview and bounded autonomous execution.

## Phase 2.5 — Sound, plugins and mixing
- [ ] Discover supported plugin parameters.
- [ ] Add allowlisted parameter and mixer operations.

## Phase 2.6 — Autonomous agent
- [ ] Typed action plans and deterministic validation.
- [ ] Permission policy, action log, snapshots and recovery.
- [ ] Approval for destructive actions and project-file overwrites.

## Safety principles
- Gemini proposes; deterministic local code validates and executes.
- Never execute arbitrary model-generated Python.
- Autonomous actions are allowlisted, bounded and logged.
- Destructive actions require explicit approval.
- Report success only after FL Studio state is verified.
