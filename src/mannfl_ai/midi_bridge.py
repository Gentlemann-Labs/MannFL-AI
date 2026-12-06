"""Read-only MIDI request/response bridge for FL Studio.

No hardware is touched at import time. The companion owns the two ports and
polls the FL script; it never sends project-changing commands.
"""
import os
import threading
import time
import json

REQUEST_PORT = "MannFL AI Virtual Port"
RESPONSE_PORT = "MannFL AI Return"
PREFIX = (0x7D, 77, 70, 76, 49)


class MidiBridge:
    def __init__(self, backend=None):
        self.backend = backend
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.thread = None
        self.last_seen = None
        self.data = None
        self.detail = "MIDI bridge starting"
        self.pending = None
        self.sequence = 0
        self.snapshot_request = None
        self.snapshot_ready = threading.Event()
        self.snapshot_result = None
        self.snapshot_serial = 0
        self.scan_lock = threading.Lock()
        self.page_ready = threading.Event()
        self.page_request = None
        self.page_result = None
        self.page_serial = 0

    def capture_snapshot(self, timeout=5):
        if not self.scan_lock.acquire(blocking=False):
            raise RuntimeError("A project scan is already in progress")
        try:
            snapshot = self._capture_summary(timeout)
            coverage = {}
            for kind, key, size in ((114, "channels", 4), (115, "mixer_tracks", 1), (116, "playlist_tracks", 4), (113, "patterns", 4)):
                entries = []
                reason = None
                total = None
                try:
                    for page in range(128):
                        result = self._capture_page(kind, page, timeout)
                        reported = result.get("total")
                        if reported is None:
                            reason = "The FL Studio API did not report a track count"
                            break
                        if not isinstance(reported, int) or reported < 0:
                            reason = "Invalid track count returned"
                            break
                        if total is not None and reported != total:
                            reason = "Project changed during scan; retry for a consistent snapshot"
                            break
                        total = reported
                        if result.get("error"):
                            reason = result["error"]
                            break
                        page_items = result.get("items")
                        expected = min(size, max(0, total - page * size))
                        if not isinstance(page_items, list) or len(page_items) != expected:
                            reason = "Incomplete page received"
                            break
                        entries.extend(page_items)
                        if len(entries) >= total:
                            break
                    else:
                        if total is not None and len(entries) < total:
                            reason = "MIDI page limit reached"
                except RuntimeError as exc:
                    reason = str(exc)
                snapshot[key] = entries
                coverage[key] = {"returned": len(entries), "reported_total": total,
                                 "complete": reason is None and total is not None and len(entries) == total,
                                 "reason": reason}
            snapshot["coverage"] = coverage
            snapshot["limits"] = "Counts indicate enumeration only; field values may be unavailable or names shortened. Up to 512 channels, patterns and Playlist tracks and 128 Mixer tracks are scanned. Mixer Current utility track and slots beyond the first 10 are not included. Playlist clip placement, notes, audio and plugin parameter settings are not included. Capture occurs over time."
            return snapshot
        finally:
            self.scan_lock.release()

    def inspect_mixer_plugin(self, track, slot, timeout=5):
        """Read one effect's exposed parameters; no FL state is changed.

        Counts and identity are verified across pages, but parameter values can
        still change while FL is playing or automation runs.
        """
        if isinstance(track, bool) or not isinstance(track, int) or not 0 <= track <= 127:
            raise ValueError('Mixer track index must be 0–127')
        if isinstance(slot, bool) or not isinstance(slot, int) or not 0 <= slot <= 9:
            raise ValueError('Mixer effect slot index must be 0–9')
        if not self.status()['connected']:
            raise RuntimeError('FL Studio is not connected')
        if not self.scan_lock.acquire(blocking=False):
            raise RuntimeError('Another project scan is already in progress')
        try:
            from datetime import datetime, timezone
            result = {'track':track, 'slot':slot, 'slot_display':slot + 1, 'plugin_name':None,
                      'parameters':[], 'captured_at':datetime.now(timezone.utc).isoformat()}
            reason, reported = None, None
            for page in range(128):
                try:
                    response = self._capture_page(112, page, timeout, track, slot)
                except RuntimeError as exc:
                    reason = str(exc)
                    break
                if not isinstance(response, dict):
                    reason = 'Invalid parameter page'
                    break
                if response.get('error'):
                    reason = str(response['error'])
                    break
                count = response.get('total')
                name = response.get('plugin_name')
                if response.get('track') != track or response.get('slot') != slot:
                    reason = 'Mixer location changed during scan'
                    break
                if not isinstance(count, int) or isinstance(count, bool) or count < 0:
                    reason = 'Plugin parameter count unavailable'
                    break
                if page == 0:
                    result['plugin_name'] = name
                    reported = count
                elif count != reported or name != result['plugin_name']:
                    reason = 'Plugin identity or parameter count changed during scan'
                    break
                items = response.get('items')
                expected = min(4, max(0, count - page * 4))
                if not isinstance(items, list) or len(items) != expected or any(not isinstance(item, dict) or item.get('index') != page * 4 + i for i, item in enumerate(items)):
                    reason = 'Incomplete parameter page received'
                    break
                result['parameters'].extend(items)
                if len(result['parameters']) >= reported:
                    break
            else:
                reason = 'Parameter scan limit reached (512 parameters)'
            result['coverage'] = {'returned':len(result['parameters']), 'reported_total':reported,
                                  'complete':reason is None and reported is not None and len(result['parameters']) == reported,
                                  'reason':reason}
            result['limitations'] = ('Read-only values exposed by FL Studio for this effect only; names and display text may be truncated or unavailable. '
                                     'Normalized values do not imply Hz or dB. Some settings, hidden state and automation may not be exposed; '
                                     'values may change during the scan. Plugin identity matching by name and parameter count is not a unique instance ID.')
            return result
        finally:
            self.scan_lock.release()

    def _capture_summary(self, timeout=5):
        if not self.status()["connected"]:
            raise RuntimeError("FL Studio is not connected")
        with self.lock:
            if self.snapshot_request is not None:
                raise RuntimeError("A snapshot is already in progress")
            self.snapshot_serial = (self.snapshot_serial + 1) % 128
            request_id = self.snapshot_serial
            self.snapshot_result = None
            self.snapshot_ready.clear()
            self.snapshot_request = {"id": request_id, "sent": False}
        try:
            if not self.snapshot_ready.wait(timeout):
                raise RuntimeError("No project snapshot received; update the FL Studio MIDI script and retry")
            with self.lock:
                if self.snapshot_result is None:
                    raise RuntimeError("Project snapshot was interrupted")
                return self.snapshot_result
        finally:
            with self.lock:
                if self.snapshot_request and self.snapshot_request["id"] == request_id:
                    self.snapshot_request = None

    def _capture_page(self, kind, page, timeout, track=None, slot=None):
        with self.lock:
            self.page_serial = (self.page_serial + 1) % 128
            token = self.page_serial
            self.page_result = None
            self.page_ready.clear()
            self.page_request = {"kind": kind, "page": page, "token": token, "sent": False, "track":track, "slot":slot}
        try:
            if not self.page_ready.wait(timeout):
                raise RuntimeError("MIDI page timed out; check the FL Studio script and connection")
            with self.lock:
                return self.page_result
        finally:
            with self.lock:
                self.page_request = None

    def start(self):
        if self.thread is None:
            self.thread = threading.Thread(target=self._run, name="MannFL-MIDI", daemon=True)
            self.thread.start()

    def stop(self):
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=3)

    def status(self):
        with self.lock:
            age = time.monotonic() - self.last_seen if self.last_seen is not None else None
            connected = age is not None and age <= 8
            return {"connected": connected,
                    "last_seen_seconds_ago": round(age, 1) if age is not None else None,
                    "integration": "MIDI request/response (read-only)",
                    "detail": self.detail if connected or self.last_seen is None else "FL Studio response expired; waiting for a new reply",
                    "data": self.data if connected else None}

    @staticmethod
    def _port(names, wanted):
        matches = [n for n in names if n == wanted or n.startswith(wanted + " ")]
        if len(matches) != 1:
            raise RuntimeError("Expected one MIDI port named '%s'; found %d" % (wanted, len(matches)))
        return matches[0]

    def _accept(self, message):
        if message.type != "sysex":
            return False
        raw = tuple(message.data)
        if len(raw) >= 7 and raw[:5] == (0x7D, 77, 70, 76, 51):
            if len(raw) > 856 or any(not isinstance(v, int) or not 0 <= v <= 127 for v in raw):
                return False
            try:
                result = json.loads(bytes(raw[6:]).decode("ascii"))
            except (ValueError, UnicodeError):
                return False
            with self.lock:
                request = self.page_request
                if not isinstance(result, dict) or not request or not request["sent"] or raw[5] != request["token"] or result.get("kind") != request["kind"] or result.get("page") != request["page"]:
                    return False
                if request['kind'] == 112 and (result.get('track') != request['track'] or result.get('slot') != request['slot']):
                    return False
                self.page_result = result
                self.page_ready.set()
            return True
        if len(raw) >= 7 and raw[:5] == (0x7D, 77, 70, 76, 50):
            if len(raw) > 856 or any(not isinstance(v, int) or not 0 <= v <= 127 for v in raw):
                return False
            try:
                snapshot = json.loads(bytes(raw[6:]).decode("ascii"))
            except (ValueError, UnicodeError):
                return False
            if not isinstance(snapshot, dict) or not isinstance(snapshot.get("channels"), list) or not isinstance(snapshot.get("patterns"), list):
                return False
            with self.lock:
                if not self.snapshot_request or raw[5] != self.snapshot_request["id"] or not self.snapshot_request["sent"]:
                    return False
                self.snapshot_result = snapshot
                self.snapshot_ready.set()
            return True
        if len(raw) != 12 or raw[:5] != PREFIX:
            return False
        nonce, api, playing, ch_hi, ch_lo, mix_hi, mix_lo = raw[5:]
        if any(not isinstance(v, int) or not 0 <= v <= 127 for v in raw):
            return False
        if playing not in (0, 1, 127):
            return False
        with self.lock:
            if self.pending is None or nonce != self.pending:
                return False
            self.pending = None
            self.last_seen = time.monotonic()
            self.data = {"script_api_version": str(api) if api != 127 else None,
                         "playing": None if playing == 127 else bool(playing),
                         "channel_count": None if ch_hi * 128 + ch_lo == 16383 else ch_hi * 128 + ch_lo,
                         "mixer_track_count": None if mix_hi * 128 + mix_lo == 16383 else mix_hi * 128 + mix_lo,
                         "project": None}
            self.detail = "FL Studio MIDI response received"
        return True

    def _run(self):
        try:
            if self.backend is None:
                import mido
                # pygame-ce supplies a PortMidi backend with Windows wheels for
                # Python 3.13+. Select explicitly; Mido otherwise uses RtMidi.
                mido.set_backend("mido.backends.pygame")
                self.backend = mido
        except (ImportError, OSError) as exc:
            with self.lock:
                self.detail = "MIDI dependencies unavailable: %s" % exc
            return
        mido = self.backend
        request_name = os.environ.get("MANNFL_MIDI_REQUEST_PORT", REQUEST_PORT)
        response_name = os.environ.get("MANNFL_MIDI_RESPONSE_PORT", RESPONSE_PORT)
        while not self.stop_event.is_set():
            try:
                if request_name == response_name:
                    raise RuntimeError("Request and response ports must be different")
                out_name = self._port(mido.get_output_names(), request_name)
                in_name = self._port(mido.get_input_names(), response_name)
                with mido.open_input(in_name) as input_port, mido.open_output(out_name) as output_port:
                    with self.lock:
                        self.detail = "MIDI ports open; waiting for FL Studio response"
                    next_request = 0.0
                    while not self.stop_event.is_set():
                        now = time.monotonic()
                        if now >= next_request:
                            self.sequence = (self.sequence + 1) % 128
                            with self.lock:
                                self.pending = self.sequence
                            output_port.send(mido.Message("control_change", channel=15,
                                                          control=119, value=self.sequence))
                            next_request = now + 3
                        with self.lock:
                            snapshot_id = None
                            if self.snapshot_request and not self.snapshot_request["sent"]:
                                snapshot_id = self.snapshot_request["id"]
                                self.snapshot_request["sent"] = True
                        if snapshot_id is not None:
                            output_port.send(mido.Message("control_change", channel=15, control=118, value=snapshot_id))
                        with self.lock:
                            page_request = None
                            if self.page_request and not self.page_request["sent"]:
                                page_request = self.page_request.copy()
                                self.page_request["sent"] = True
                        if page_request is not None:
                            if page_request['kind'] == 112:
                                output_port.send(mido.Message("control_change", channel=15, control=110, value=page_request['track']))
                                output_port.send(mido.Message("control_change", channel=15, control=111, value=page_request['slot']))
                            output_port.send(mido.Message("control_change", channel=15, control=117, value=page_request["page"]))
                            output_port.send(mido.Message("control_change", channel=15, control=page_request["kind"], value=page_request["token"]))
                        for message in input_port.iter_pending():
                            self._accept(message)
                        self.stop_event.wait(0.05)
            except Exception as exc:
                with self.lock:
                    self.last_seen = None
                    self.data = None
                    self.pending = None
                    self.detail = "MIDI connection unavailable: %s" % exc
                self.stop_event.wait(3)


bridge = MidiBridge()
