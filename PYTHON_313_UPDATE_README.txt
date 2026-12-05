MannFL AI Python 3.13 MIDI dependency update
Based on main commit 65fe9ac3b962273e3000eab27ec121b06935c423.

This archive includes only the changed files, not a complete repository. The files have not been pushed to GitHub. Copy them into the local repository, preserving paths, and review the changes with GitHub Desktop. Do not overwrite newer local work. No change to the FL Studio controller script is needed.

The MIDI bridge now explicitly selects mido.backends.pygame and uses pygame-ce/PortMidi instead of python-rtmidi. Install and run with the same Python version:
  py -3.13 -m pip install -e ".[desktop]"
  py -3.13 -m mannfl_ai.desktop

The automated tests use simulated ports. Installation and MIDI communication on the target Windows/FL Studio machine remain unverified.
