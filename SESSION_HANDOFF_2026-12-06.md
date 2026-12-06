# MannFL AI — product, engineering and session handoff

**Prepared:** 2026-12-06 (India time)  
**Repository reviewed:** Gentlemann-Labs/MannFL-AI, `main`  
**Reviewed commit:** `2860624e97459b176ceb61bac7a1a3971bb79ad1`  
**Purpose:** Preserve the meaningful decisions, experiments, results, problems and next steps discussed with Kaushal. This is a structured handoff, not a verbatim transcript. The earlier [2026-12-05 handoff](SESSION_HANDOFF_2026-12-05.md) is historical; its socket-era blocker was superseded by the MIDI handshake described below.

## 1. Product vision and user preferences

MannFL AI should be a beginner-friendly AI co-producer available from FL Studio's F8 Plugin Picker as a floating effect window. The user wants help with composition, harmony, sound selection, arrangement, producing, mixing, mastering and vocal recording—even without music theory knowledge or trained ears. Advice should be concrete: identify the verified Mixer track, plugin and exposed control where possible, explain why and show how to compare the change by ear. Ask for missing evidence rather than fabricate current settings or claim an unheard sound is defective.

Desired future capability is broad read access to active project context, stock and third-party plugin details, EQ/settings, channels, Mixer routing, Playlist arrangement and professionally prepared reference projects. The user wants to work directly in FL without manually exporting/uploading tracks. Full-length, individual-track analysis in the background, including without playback, is a goal **not currently delivered**. The user is comfortable with project access, but conversation data and private work must only leave the computer when the user intentionally sends it. Do not commit API keys, song files, screenshots or personal identifiers.

A compact FL-inspired interface is preferred: song-specific chats, one message box, manually pasted screenshots, readable responses, clear audio/project context and minimal controls. The production/mixing/mastering/vocal dropdown was removed in favor of following the user's question. Project cards can be selected for details and AI context. The user wishes to install once, open FL and launch MannFL without Python commands; Python may be bundled internally.

## 2. Confirmed observations vs source status

| Area | Evidence / status |
| --- | --- |
| Controller and MIDI handshake | User reported script API 45, successful connection and live playing state. A three-minute playback test remained connected; stopping playback updated `playing` to false. This confirms that configuration at that time, not every future installation. |
| Project data | User reported the app read project names/settings to a useful extent. Exact coverage, plugin types and versions were not documented; do not infer complete project or parameter coverage. |
| Listening | User reported that the app heard some beats and responded. This is not a benchmark of musical, vocal or harmony expertise, nor proof that the latest mixer-tap build works. |
| VST and installer | A VST was opened in FL previously; the newest automatic-start/tap version still needs real-machine validation. User reported an older version appearing, an unexplained `Error code: 9`, and an installer locked-file error. |
| GitHub CI | The Windows installer workflow run [47600097664](https://github.com/Gentlemann-Labs/MannFL-AI/actions/runs/47600097664) completed successfully for reviewed commit `2860624e97459b176ceb61bac7a1a3971bb79ad1`. A successful build/smoke check does not establish successful installation, FL behavior, correct audio or Gemini quality. |
| Gemini key | User saw `Invalid API key format` in an installed build. Current source accepts printable non-whitespace key characters; successful key saving and live Gemini authentication after the fix have not been confirmed. Never request the key itself. |
| Clipboard | UI has image paste; local tests included mocked clipboard behavior. Actual Windows WebView2 paste behavior has not been confirmed. |
| Final installer update | Current `main` contains the installer path and icon changes. User had not yet reported the result of installing this latest version when this handoff was prepared. |

## 3. Architecture at the reviewed commit

- `plugin/MannFLAI/Plugin.cpp`: JUCE VST3 effect/window, local dashboard and opt-in Mixer insert audio tap. Its worker launches the bundled companion from the user's local app data when needed. It is not a native docked FL sidebar.
- `plugin/MannFLAI/AudioFifo.h` and `CAPTURE_PROTOCOL.md`: bounded FIFO and local UDP tap transport. Audio callback must remain free of network, disk, allocation and blocking operations. The tap is passive and is intended to leave the signal unchanged; full FL behavior is unverified.
- `src/mannfl_ai/server.py`: loopback HTTP companion at `127.0.0.1:8765`, chat, settings, references, plugin inspection and audio endpoints. `track_audio.py` receives local tap PCM on UDP 8766. UDP source IDs are local and unauthenticated; they are not verified FL track names.
- `integrations/fl-studio/MannFLAI/device_MannFLAI.py` and `src/mannfl_ai/midi_bridge.py`: two-port, read-only MIDI request/response bridge. FL embedded socket creation failed in the user's setup, so do not reinstate the old socket heartbeat as the main transport.
- `src/mannfl_ai/ai.py`: Gemini Developer API adapter; selected information, audio and/or images are sent when the user submits a message. AI proposes advice; no project-editing engine is implemented.
- `src/mannfl_ai/listening.py`, `deep_analysis.py`, `harmony.py`: Windows output capture, signal measurements and experimental spectral triad hints. This is not a validated professional listening model.
- `src/mannfl_ai/chats.py`, `references.py`: local song chat text and named reference snapshots. Images and audio are not retained in chat history. Model context is limited to up to 12 recent text messages plus selected current attachments; the model is not trained by these chats.
- `src/mannfl_ai/web/index.html`: single chat composer with pasted image, local listening controls, compact grid for project/audio/AI settings, project references and one-effect inspection.
- `packaging/mannfl.iss`, `packaging/start_bridge.py`, `.github/workflows/build-windows-installer.yml`: experimental installer, frozen companion and Windows build workflow. Installer uses the system VST3 location and needs elevation; the companion is installed under the user's local app data.

## 4. Actual data and limits

**Read-only project scan.** Pages enumerate bounded Channel Rack and pattern names, Mixer tracks and the first 10 effect slots, channel-to-Mixer target and selected Mixer values, and available Playlist track metadata. The bridge caps scans and reports enumeration coverage; missing fields and truncated names remain possible. A captured project reference is a snapshot, not continuously refreshed or guaranteed to match the currently open project. It is selected by the user and sent with subsequent messages until deselected.

**Plugin inspector.** A user selects one Mixer track/effect from a captured reference; the app requests the *current* FL Mixer slot. It reads up to 512 parameters when exposed: parameter name, normalized value and optional display string. A five-minute in-memory inspection ID attaches the snapshot to chat; automation or edits can make it stale sooner. Identity matching is not a stable unique plugin-instance ID. Missing strings/hidden state cannot be invented; normalized values must not be assumed to be Hz/dB. VST instruments, all plugin state, a complete EQ map and automatic all-plugin scans are not guaranteed. Need validation using one FL stock EQ and one third-party plugin.

**Playlist.** The current scan does not read a complete clip map, MIDI notes, arrangements or automation curves. A pasted screenshot offers visual evidence only for what is visible; it cannot replace a complete project representation. Normal Playlist rows do not necessarily correspond 1:1 with Mixer channels.

**Audio.** The Windows-output recorder retains up to 30 seconds while MIDI reports FL playback and can contain other applications. The opt-in Mixer tap receives actual input to that plugin slot only when the host processes it; signal depends on routing and slot position. Up to four tap sources are retained, capped at 30 seconds and a 10 MiB WAV limit; buffer duration may be shorter at high sample rates. Packet/drop counters exist. It does not analyze an unplayed entire project, automatically isolate instruments, or send unlimited audio to Gemini. Source IDs must be matched by the user; never label a tap as a verified track without evidence.

**Measurements/harmony.** Sample peak, unweighted RMS, stereo correlation, rough band energy, crest factor and spectral centroid are indicative measures—not LUFS, true peak, professional mastering certification or a diagnosis. Experimental template chord candidates can be wrong in full mixes; silence/noise/single-note gating reduces some false claims. Optional Essentia key extraction only works if separately available; Essentia is not bundled and Spotify Basic Pitch is not integrated. Windows/Python compatibility, licensing, model weights and actual accuracy need testing before packaging. Source analysis does not prove emotional impact or vocal quality.

**Settings/privacy.** In-app Gemini settings save the key as plaintext in the Windows user profile; status only says key present, not verified. Gemini needs internet and an eligible model/key; quota and costs depend on account. Free-tier submitted content may be used under Google's applicable terms. Model/provider behavior is not equivalent to private training. A future user-controlled reference/retrieval system is an option; it has not been implemented. Preserve source/measurement/uncertainty distinctions in all prompts.

## 5. MIDI configuration and troubleshooting history

The working setup used two loopMIDI ports named `MannFL AI Virtual Port` and `MannFL AI Return`; port **10** was later used instead of 50. In FL: enable the Virtual Port in Input, select MannFL AI as controller and set input port 10; set the Return device in Output to 10. A screenshot showed both output devices assigned 10; the intended configuration unassigns the Virtual Port output (`---`) to avoid ambiguity. User reports FL may reassign it on reopening; root cause and persistence remain unverified. loopMIDI remains required for this MIDI metadata path and is not installed by the package. Mixer tap is separate from MIDI and requires an enabled plugin tap plus host processing.

Earlier failures: Python 3.15 installation failed building `python-rtmidi` with no compiler; Python 3.13 was available and later MIDI communication worked. FL script socket creation raised `SystemError`; the MIDI design replaced it. Mixing `copy /Y` with PowerShell invoked `Copy-Item` incorrectly; use File Explorer or proper PowerShell syntax when needed. Do not change the user's known-working port configuration casually.

## 6. Installation, packaging and outstanding issues

The user wants no terminal or separate Python install. Push reviewed code through GitHub Desktop; run **Build MannFL AI Windows installer (experimental)** and download its artifact. The installer bundles the companion runtime and VST3; its optional controller task may replace the FL MIDI script and is unchecked by default. It installs VST3 to `C:\Program Files\Common Files\VST3` and needs administrator approval. A prior per-user VST copy may still exist; identify duplicates in FL Plugin Manager before removal. Companion remains under `%LOCALAPPDATA%\MannFLAI\Companion`.

User reported `DeleteFile failed; code 5` replacing `ucrtbase.dll`, consistent with an in-use or inaccessible file but not definitively diagnosed. Save work, stop companion using its AI-settings update control, close FL, and check Task Manager for a remaining `MannFLAI-Bridge.exe` before retry. Current installer enables Windows Restart Manager prompts; do not assume it succeeds or forcibly close the user's unsaved project.

`AppPublisher`/version company is Gentlemann Labs; installer and companion icon are included. Windows may still show **Unknown publisher** until the installer is signed using a trusted code-signing certificate. FL Plugin Picker artwork is not automatically installed by the EXE icon. `Error code: 9` during an earlier plugin open remains unexplained because the full dialog/version was not provided; do not assert a cause or claim it is fixed.

## 7. Implementation history / decisions

1. Basic FL script initialization and callback checks led to a local HTTP heartbeat attempt. FL's embedded Python could not create the socket reliably; a read-only two-port MIDI request/response protocol replaced it.
2. Connection troubleshooting covered package installation, Python environment, matching port numbers and distinguishing MIDI script from an older socket script. Sustained MIDI transport was observed working with playback.
3. User requested an FL-floating F8-accessible interface, FL-like compact styling, persistent song chats and references, manual screenshot paste, and desktop-output listening without using speakers/microphone or manually exporting a track.
4. Experimental reference scanning, selected-plugin inspection, output/audio tap, local mix metrics and tentative harmony hints were developed. These are bounded prototypes, not full DAW access or professional analysis guarantees.
5. The product shifted toward one chat composer and a compact setup grid. Automatic focus replaces the four-purpose dropdown. The mixer is preferred for tapping routed audio; master captures the sum; Playlist selection by itself is not equivalent.
6. Windows packaging bundles the runtime, starts the companion from the plugin, and exposes AI settings in the UI. The user manually pushes updates; the latest source was reviewed here, and GitHub build success is recorded above.
7. User requested full personalized learning from professional projects. Present behavior is prompt context and local text storage, not automatic training. Investigate retrieval, licensing and evidence-based evaluation before promising specialized fine-tuning or expert hearing.

## 8. Next actions (in priority order)

1. **Confirm installed version:** test the latest successful installer, distinguish existing VST copies and get the complete Error 9 dialog if it recurs. Verify automatic startup, path, update locking and image paste on Windows. Do not request API secrets.
2. **Confirm MIDI stability:** verify exact input/output configuration, actual ports across restarts, script output and heartbeat; determine why the unused output reacquires port 10.
3. **Validate Gemini:** save key without revealing it, send a text-only message, record exact sanitized HTTP status/details; then test pasted image and audio with a supported model and account quota.
4. **Validate project/plugin reads:** on a disposable test project, compare snapshot coverage and current project identity; test one stock EQ and one third-party plugin. Compare real knob values, units, automation changes and stale/partial detection.
5. **Validate Mixer tap and quality:** test master, isolated instrument and live vocal at several sample rates; check level, sample routing, dropout counters, host stability, UI source ID and no signal alteration. Compare estimates against known audio and known chords; avoid unjustified engineering advice.
6. **Improve project context:** provide freshness, identity and evidence provenance; expose supported Mixer routing and parameter values, then investigate Playlist/notes using documented interfaces or explicit visible screenshots. Do not promise universal VST state.
7. **Longer listening and personalized references:** design bounded storage/streaming and user-controlled retention, explain host-render/playback constraints and provider limits; investigate validated open-source music analysis and licenses separately. The user does not want manual exports as the primary workflow.

## 9. Existing documentation that needs reconciliation

`README.md` has been lightly updated alongside this handoff. `docs/ARCHITECTURE.md`, `docs/INSTALLATION_WINDOWS.md`, `docs/FL_PLUGIN_RECORDER.md`, `docs/REFERENCE_AND_AUDIO.md` and `ROADMAP.md` contain earlier phase descriptions or setup instructions and should be reviewed against the actual source and the latest installer before being treated as current. Preserve historical context where useful; update operational instructions only after real FL verification. Do not call the source prototype production-ready.
