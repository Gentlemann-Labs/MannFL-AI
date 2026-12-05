# FL Studio window and output recorder — experimental

MannFL AI includes source for a VST3 plugin window that hosts the local dashboard. This source has not been built or tested in FL Studio. It requires WebView2 and the Python companion server, and is a floating plugin window rather than an FL-native docked sidebar. See plugin/MannFLAI/README.md for build steps and JUCE licensing information.

## Recorder

Start the Python companion with `py -3.13 -m mannfl_ai.server` after installing `py -3.13 -m pip install -e ".[desktop]"`. Select the Windows output used by FL Studio ASIO, press Arm recorder, then play the project. While armed, the app checks the FL Studio MIDI heartbeat and buffers up to 30 seconds of audio in memory while playback is reported active. Playback reporting updates roughly every three seconds, so the recording can start or stop late and can include a short period after stopping. If the connection drops it stops adding audio.

Windows output loopback captures every application playing through that endpoint, not isolated FL Studio audio. If FL uses an exclusive-mode device or a different output, the capture may be silent. No microphone input or manual audio export is required. When the user presses Analyze recorded audio, the buffered audio, question and selected reference are sent to Google Gemini. Stop recorder stops capture but retains the buffer in memory; Clear audio removes it. Closing the server stops capture. Network costs and data terms depend on the user's Gemini account. No local audio file is written.

This is a prototype. Windows audio capture, timing, selected Gemini model and VST3 host compatibility must be verified in the actual environment. The audio plugin does not perform audio DSP or direct plugin-bus capture. Existing MIDI connection and project snapshot behavior remain separate.
