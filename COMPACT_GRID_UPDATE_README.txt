MannFL AI compact grid and API-key format update

Changes-only source update for the earlier One-Click Installer Source package. Merge into your existing repository and review changes, preserving newer edits. No changes have been pushed.

The chat now fills the available plugin window, with the composer visible and project, listening, and AI settings in a compact three-column grid. Chat text remains 16px. The former guidance dropdown is removed: the AI receives automatic guidance based on your question. A shorter, FL-toned native plugin toolbar retains the local audio toggle, source ID and reload. The earlier API-key format validation fix is also included. It permits printable non-whitespace keys without assuming a specific format; Google still decides whether a key is valid.

Push with GitHub Desktop and run 'Build MannFL AI Windows installer (experimental)' from GitHub Actions, download and run the built installer. Stop the existing companion using AI settings before closing FL Studio and updating. Both the VST and companion must be updated because this package modifies native plugin code and dashboard/backend. The package is source code, not a built installer. A working Gemini key and virtual MIDI port setup are still needed for relevant features.

MIDI: FL input 'MannFL AI Virtual Port' must use port 10 with MannFL AI controller enabled; FL output 'MannFL AI Return' must use port 10; FL output 'MannFL AI Virtual Port' should be unassigned (---) to avoid duplicate linked outputs. The script cannot guarantee FL will persist these device settings; the reason for reassignment after restart is not confirmed. No MIDI routing is changed by this update.

48 Python tests, mocked clipboard tests and standalone audio FIFO test pass locally. Visual layout, actual Windows VST build, MIDI persistence and FL Studio integration have not been tested here.
