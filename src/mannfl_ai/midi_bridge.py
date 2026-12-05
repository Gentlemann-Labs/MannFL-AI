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

    def capture_snapshot(self, timeout=5):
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
