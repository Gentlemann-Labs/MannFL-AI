MannFL AI — reference projects and audio prototype
Based on GitHub main commit 9b38d73141d2f41b452b26a364e154d7409a40e2.

Changes-only package: copy files into your local repository preserving folders, review before overwriting newer work, and push manually. These files have not been pushed to GitHub. The revised FL Studio controller script must also be copied into FL Studio's Settings\Hardware\MannFLAI folder. Detailed instructions are in docs/REFERENCE_AND_AUDIO.md.

Validated using simulated FL MIDI callbacks, mocked Gemini calls, HTTP requests and local persistence. The expanded snapshot, audio playback analysis and Gemini model compatibility require testing on the target Windows/FL Studio computer and real Google API.

First prototype: bounded snapshot of the current FL project; up to 8 channels and 6 patterns, with truncation, and selected audio WAV/MP3 up to 4 MB. Plugin settings, whole-project indexing, audio reference storage, local audio measurements, live listening, and changes to FL Studio are not implemented.
