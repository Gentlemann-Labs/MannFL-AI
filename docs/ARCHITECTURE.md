# Architecture

## Design goals

1. Work alongside FL Studio without pretending to be a native Image-Line plugin.
2. Keep project data local unless the user deliberately shares it.
3. Separate DAW integration, project parsing, music analysis, AI providers, and UI.
4. Make project-changing operations explicit and reversible.
5. Degrade gracefully when a FL Studio API or project format does not expose a feature.

## Components

### FL Studio adapter

A thin integration layer based only on documented and tested interfaces. The first prototype is a user MIDI-controller script. It is not a complete project API.

### Local companion bridge

A separate Windows process intended to host the UI, project-context processing, and AI provider clients. It should bind to localhost and use a narrow, validated message protocol.

### Project context

A versioned, provider-neutral representation of supported project facts. Example fields may include tempo, time signature, track labels, pattern metadata, and selected MIDI data. Fields must be omitted when they cannot be reliably obtained.

### Music analysis

Independent utilities for MIDI parsing, rhythm summaries, pitch-class analysis, and optional audio analysis. Analysis results should communicate uncertainty and avoid claiming perfect key detection.

### AI provider

An optional adapter for external AI APIs. The application must disclose what context is sent and must never store API secrets in the repository.

### User interface

A companion panel that shows the current context, assistant response, and proposed actions. The user should be able to inspect and approve any operation that changes a project.

## Data flow

```text
User action
   ↓
FL Studio adapter or explicit file selection
   ↓
Validated local context
   ↓
Analysis tools
   ↓
Optional AI provider (only with user consent)
   ↓
Explanation / proposal
   ↓
User review and approval
```

## Important integration constraint

The FL Studio MIDI Controller Scripting API is designed for controller integration. It should not be assumed to provide unrestricted access to all internal project data or arbitrary plugin state. Every planned capability must be checked against official documentation and tested on supported versions.
