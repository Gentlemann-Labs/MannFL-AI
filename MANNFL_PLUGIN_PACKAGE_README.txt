MannFL AI experimental FL Studio window and recorder
Based on GitHub main commit ba3e39e03e0407e58767f94c6db17768ba584c90.

Changes-only package. Copy into your repository preserving paths and review in GitHub Desktop. Changes have not been pushed. The .github/workflows folder is essential to the Windows build workflow.

Included: FL-inspired dashboard, in-memory Windows output recorder, VST3 source using JUCE, and a manually started GitHub Actions Windows build workflow. The VST3 BINARY IS NOT INCLUDED and the source has NOT been compiled or tested in FL Studio. No FL Studio controller script update is needed. The Python server and loopMIDI must run alongside the plugin. The VST is a floating FL plugin window, not a native docked sidebar.

The recorder uses a selected Windows output endpoint (which may include other applications), arms manually and captures during reported FL playback. It holds up to 30 seconds in memory; Gemini receives audio only after an Analyze request. Playback status can lag several seconds. SoundCard/NumPy must be installed. 17 automated tests passed using mocked MIDI/audio/provider services; real Windows output, Gemini, and VST hosting have not been tested.

After manually pushing, use GitHub Actions > Build MannFL AI VST3 (experimental) > Run workflow, then download the build artifact only if it completes successfully. Full setup and license notes: plugin/MannFLAI/README.md and docs/FL_PLUGIN_RECORDER.md.
