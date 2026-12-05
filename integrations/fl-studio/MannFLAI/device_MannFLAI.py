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
    if (event.status & 0xFF) != 0xBF or event.data1 not in (118, 119):
        return
    event.handled = True
    if event.data1 == 118:
        _snapshot(event.data2 & 0x7F)
        return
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


def _value(fn, fallback=None):
    try:
        return fn()
    except Exception:
        return fallback


def _snapshot(nonce):
    """Return a bounded snapshot; no plugin or project state is changed."""
    try:
        import patterns
        import plugins
        import json
        if not device.isAssigned():
            print("MannFL AI: snapshot failed: MIDI output not linked.")
            return
        count = _value(lambda: channels.channelCount(1), 0)
        pattern_count = _value(patterns.patternCount, 0)
        items = []
        for i in range(min(max(0, count), 8)):
            name = _value(lambda: channels.getChannelName(i, True), None)
            plugin = _value(lambda: plugins.getPluginName(i, -1, 0, True), None)
            items.append({"name": str(name)[:24] if name is not None else None,
                          "plugin": str(plugin)[:24] if plugin is not None else None})
        names = []
        for i in range(1, min(max(0, pattern_count), 6) + 1):
            name = _value(lambda: patterns.getPatternName(i), None)
            names.append(str(name)[:24] if name is not None else None)
        title = _value(general.getProjectTitle, None)
        payload = {"title": str(title)[:40] if title is not None else None,
                   "tempo": _value(mixer.getCurrentTempo, None),
                   "channel_count": count, "pattern_count": pattern_count,
                   "channels": items, "patterns": names,
                   "limits": "Up to 8 channels and 6 patterns; some entries may be omitted to fit MIDI. Plugin settings are not captured."}
        encoded = json.dumps(payload, ensure_ascii=True, separators=(',', ':')).encode('ascii')
        while len(encoded) > 850 and (items or names):
            (items if items else names).pop()
            encoded = json.dumps(payload, ensure_ascii=True, separators=(',', ':')).encode('ascii')
        if len(encoded) > 850:
            raise ValueError("snapshot exceeds MIDI size limit")
        device.midiOutSysex(bytes([0xF0, 0x7D, 77, 70, 76, 50, nonce]) + encoded + bytes([0xF7]))
        print("MannFL AI: project snapshot sent.")
    except Exception as exc:
        print("MannFL AI: project snapshot failed: %s: %s" % (type(exc).__name__, exc))


def OnDeInit():
    print("MannFL AI: MIDI script unloaded.")
