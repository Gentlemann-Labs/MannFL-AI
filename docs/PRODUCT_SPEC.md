# Product specification: AI co-producer

## Product promise
MannFL AI is intended to become a capable AI co-producer for FL Studio, controlled through a dedicated floating Windows sidebar. The product should progress from explanation to project-aware planning and, where technically supported, verified execution.

## Target workflows

### MIDI and musical material
- Create and edit melodies, chords, basslines, drum patterns and fills.
- Support tempo, meter, key/scale and section-aware generation.
- Preview MIDI before importing or writing it into a project.

### Sound and plugin operation
- Search/select suitable sounds, instruments and presets.
- Read and modify supported plugin parameters.
- Configure supported native instruments and effects.
- Add third-party plugins through individually tested adapters.
- Never imply universal VST compatibility.

### Playlist and arrangement
- Inspect supported Playlist structure.
- Plan sections such as intro, verse, pre-chorus, hook, bridge and outro.
- Create, move, duplicate, resize and label clips only where supported.
- Preview the bar/track map before applying changes.

### Automation and mixing
- Create/edit supported automation clips and parameter links.
- Work with supported mixer channels, levels, panning, routing and effects.
- Validate results against the DAW state when possible.

## Task lifecycle
1. Parse the producer's natural-language request.
2. Collect the minimum relevant project context through approved adapters.
3. Build a typed task plan with explicit targets and expected changes.
4. Validate every operation against the DAW capability manifest.
5. Present a preview and identify unsupported or uncertain operations.
6. Obtain approval according to the user's policy.
7. Execute only allowlisted typed operations.
8. Verify resulting DAW state and report success, partial success or failure.
9. Record an action log and offer recovery guidance.

## Approval policy
Initial default: explicit approval before every project-changing operation. A future hybrid mode may permit narrowly scoped, low-risk actions only after the user enables it. Destructive, bulk, plugin-state, routing, overwrite and file operations always require explicit approval.

## Non-goals / constraints
- No arbitrary model-generated shell, Python or scripting execution.
- No silent edits.
- No automatic upload of project files, MIDI, audio, track names or plugin state to an AI provider.
- No claims of live project awareness until the DAW adapter supplies verifiable context.
- No promise to control every third-party plugin.
- No assumption that FL Studio controller scripting is a complete project API.

## First integration priority
Build a runtime capability-discovery layer, then validate a read-only project snapshot. After that, implement one end-to-end, reversible Playlist or MIDI operation and verify it in FL Studio before expanding coverage.
