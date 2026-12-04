# name=MannFL AI (Phase 1 Test)
"""
MannFL AI — Phase 1 discovery/load test.

This is a minimal FL Studio user MIDI-controller script.
It verifies discovery and initialisation only.

It does not read or modify project content, communicate with a companion
application, call an AI API, or generate MIDI.
"""

def OnInit():
    print("MannFL AI: Phase 1 script loaded.")

def OnDeInit():
    print("MannFL AI: Phase 1 script unloaded.")
