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
_page_index = 0
_inspect_track = 0
_inspect_slot = 0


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
    global _first_request, _page_index, _inspect_track, _inspect_slot
    # Reserved request: control change 119 on channel 16; value is request ID.
    if (event.status & 0xFF) != 0xBF or event.data1 not in (110, 111, 112, 113, 114, 115, 116, 117, 118, 119):
        return
    event.handled = True
    if event.data1 == 110:
        _inspect_track = event.data2 & 0x7F
        return
    if event.data1 == 111:
        _inspect_slot = event.data2 & 0x7F
        return
    if event.data1 == 117:
        _page_index = event.data2 & 0x7F
        return
    if event.data1 in (112, 113, 114, 115, 116):
        _read_page(event.data1, _page_index, event.data2 & 0x7F)
        return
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


def _compact_text(value, limit=50):
    # Bound the JSON-escaped representation, not just character count. Names
    # can contain unicode and all MIDI SysEx data must stay below 850 bytes.
    if value is None:
        return None
    import json
    text = str(value)[:256]
    while text and len(json.dumps(text, ensure_ascii=True)) > limit:
        text = text[:-1]
    return text


def _read_page(kind, page, nonce):
    """Read one small page of public metadata without editing the session."""
    try:
        import playlist
        import plugins
        import patterns
        import json
        if not device.isAssigned():
            return
        items = []
        if kind == 112:
            # One mixer effect's exposed parameters; no setters are called.
            import math
            track, slot = _inspect_track, _inspect_slot
            valid = _value(lambda: bool(plugins.isValid(track, slot)))
            name = _value(lambda: plugins.getPluginName(track, slot)) if valid else None
            total = _value(lambda: int(plugins.getParamCount(track, slot))) if valid else None
            if total is not None and total >= 0:
                for i in range(page * 4, min(page * 4 + 4, total)):
                    pname = _value(lambda: plugins.getParamName(i, track, slot))
                    value = _value(lambda: float(plugins.getParamValue(i, track, slot)))
                    if value is not None and not math.isfinite(value):
                        value = None
                    display = _value(lambda: plugins.getParamValueString(i, track, slot))
                    items.append({'index':i, 'name':_compact_text(pname), 'normalized_value':value,
                                  'display_value':_compact_text(display)})
            payload = {'kind':kind, 'page':page, 'track':track, 'slot':slot,
                       'plugin_name':_compact_text(name), 'valid':valid, 'total':total, 'items':items}
            if valid is False:
                payload['error'] = 'No plugin at this Mixer slot'
            elif valid is None or total is None or total < 0:
                payload['error'] = 'Plugin or parameter count unavailable'
        elif kind == 113:
            total = _value(lambda: int(patterns.patternCount()))
            start, size = page * 4 + 1, 4
            if total is not None:
                for i in range(start, min(start + size, total + 1)):
                    name = _value(lambda: patterns.getPatternName(i))
                    items.append({"index": i, "name": str(name)[:40] if name is not None else None})
        elif kind == 114:
            total = _value(lambda: int(channels.channelCount(1)))
            start, size = page * 4, 4
            if total is not None:
                for i in range(start, min(start + size, total)):
                    name = _value(lambda: channels.getChannelName(i, True))
                    plug = _value(lambda: plugins.getPluginName(i, -1, 0, True))
                    items.append({"index": i, "name": str(name)[:40] if name is not None else None,
                                  "plugin": str(plug)[:40] if plug is not None else None,
                                  "mixer_track": _value(lambda: channels.getTargetFxTrack(i, True))})
        elif kind == 115:
            count = _value(lambda: int(mixer.getTrackCount()))
            total = count + 1 if count is not None else None
            start, size = page, 1
            if total is not None and start < total:
                name = _value(lambda: mixer.getTrackName(start))
                effects = []
                effects_unavailable = False
                for slot in range(10):
                    valid = _value(lambda: plugins.isValid(start, slot))
                    if valid is None:
                        effects_unavailable = True
                    elif valid:
                        effect = _value(lambda: plugins.getPluginName(start, slot))
                        effects.append({"slot": slot + 1, "name": str(effect)[:35] if effect is not None else None})
                items.append({"index": start, "name": str(name)[:40] if name is not None else None,
                              "volume": _value(lambda: mixer.getTrackVolume(start)),
                              "pan": _value(lambda: mixer.getTrackPan(start)), "effects": effects,
                              "effects_unavailable": effects_unavailable})
        else:
            total = _value(lambda: int(playlist.trackCount()))
            start, size = page * 4 + 1, 4
            if total is not None:
                for i in range(start, min(start + size, total + 1)):
                    name = _value(lambda: playlist.getTrackName(i))
                    items.append({"index": i, "name": str(name)[:40] if name is not None else None,
                                  "muted": _value(lambda: bool(playlist.isTrackMuted(i)))})
        if kind != 112:
            payload = {"kind": kind, "page": page, "total": total, "items": items}
        encoded = json.dumps(payload, ensure_ascii=True, separators=(',', ':')).encode('ascii')
        if len(encoded) > 850:
            payload = {"kind": kind, "page": page, "total": total, "items": [],
                       "error": "Page exceeds MIDI message size; reduce long names"}
            if kind == 112:
                payload.update(track=track, slot=slot)
            encoded = json.dumps(payload, ensure_ascii=True, separators=(',', ':')).encode('ascii')
        device.midiOutSysex(bytes([0xF0, 0x7D, 77, 70, 76, 51, nonce]) + encoded + bytes([0xF7]))
    except Exception as exc:
        print("MannFL AI: metadata page failed: %s: %s" % (type(exc).__name__, exc))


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
