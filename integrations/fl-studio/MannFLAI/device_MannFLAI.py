#name=MannFL AI
"""Respond to the companion's MIDI status requests. No project changes."""
import device
import general
import channels
import mixer
import transport

# A dedicated loopMIDI input receives a reserved channel-16 CC request.
# Responses use a private/non-commercial SysEx identifier (7D).
_first_request = True


def _count(fn):
    try:
        return max(0, min(16382, int(fn())))
    except Exception:
        return 16383


def OnInit():
    global _first_request
    _first_request = True
    print("MannFL AI: MIDI script loaded. Waiting for companion requests.")
    try:
        print("MannFL AI: linked output assigned: %s; port: %s" %
              (bool(device.isAssigned()), device.getPortNumber()))
    except Exception as exc:
        print("MannFL AI: MIDI output check failed: %s" % exc)


def OnMidiMsg(event):
    global _first_request
    # Reserved request: control change 119 on channel 16; value is request ID.
    if (event.status & 0xFF) != 0xBF or event.data1 != 119:
        return
    event.handled = True
    if _first_request:
        print("MannFL AI: companion MIDI request received.")
        _first_request = False
    try:
        if not device.isAssigned():
            print("MannFL AI: no linked MIDI output. Match input/output port numbers.")
            return
        api = _count(general.getVersion)
        playing = _count(transport.isPlaying)
        channel_count = _count(lambda: channels.channelCount(1))
        mixer_count = _count(lambda: mixer.getTrackCount())
        data = bytes([0xF0, 0x7D, 77, 70, 76, 49,
                      event.data2 & 0x7F, min(api, 127), (127 if playing == 16383 else min(playing, 1)),
                      (channel_count >> 7) & 0x7F, channel_count & 0x7F,
                      (mixer_count >> 7) & 0x7F, mixer_count & 0x7F, 0xF7])
        device.midiOutSysex(data)
    except Exception as exc:
        print("MannFL AI: MIDI response failed: %s: %s" % (type(exc).__name__, exc))


def OnDeInit():
    print("MannFL AI: MIDI script unloaded.")
