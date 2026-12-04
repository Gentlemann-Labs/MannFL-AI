# Roadmap

This roadmap describes intended work, not guaranteed delivery dates.

## Phase 1 — FL Studio script discovery test

- [x] Add a minimal user controller script.
- [x] Document manual installation and rollback.
- [ ] Validate on multiple FL Studio 2026 installations.
- [ ] Collect script-output diagnostics from community testers.

**Exit criteria:** users can follow the instructions and confirm whether FL Studio discovers and initialises the script.

## Phase 2 — Local companion bridge

- [ ] Create a standalone Windows companion app.
- [ ] Add health check and structured local messages.
- [ ] Define a versioned project-context schema.
- [ ] Keep all connections bound to localhost.
- [ ] Document how users start and stop the bridge.

**Exit criteria:** companion app runs locally and safely exchanges test messages without changing a project.

## Phase 3 — Read-only project intelligence

- [ ] Investigate supported FL Studio project interchange and scripting options.
- [ ] Add user-selected project-file inspection where technically supported.
- [ ] Extract safe metadata such as tempo, time signature, track names, and pattern references when available.
- [ ] Add explicit project-file selection and privacy notice.
- [ ] Build tests using synthetic/demo projects.

**Exit criteria:** assistant can explain a supported project snapshot without editing it.

## Phase 4 — Music and MIDI intelligence

- [ ] MIDI parsing and generation.
- [ ] Key/scale and chord suggestions with confidence/uncertainty.
- [ ] Rhythm and arrangement summaries.
- [ ] Optional audio analysis of user-selected exports.
- [ ] Export generated MIDI for user review.

## Phase 5 — AI assistant

- [ ] Provider abstraction.
- [ ] Optional OpenAI API integration.
- [ ] Tool/function layer with typed inputs and outputs.
- [ ] Local configuration and API-key handling.
- [ ] Clear disclosure of what information is sent to an external provider.

## Phase 6 — Producer-approved DAW actions

- [ ] Preview proposed changes before applying.
- [ ] Undo/rollback strategy.
- [ ] Explicit confirmation for every project-changing action.
- [ ] Compatibility tests across supported FL Studio versions.
- [ ] Community beta and accessibility improvements.
