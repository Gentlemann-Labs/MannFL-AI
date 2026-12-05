#name=MannFL AI
"""Read-only local handshake. Diagnostics appear in FL Studio's Script output."""
import json
import socket
import time

HOST, PORT, INTERVAL, TIMEOUT = "127.0.0.1", 8765, 2.0, 0.15
_last_send = 0.0
_idle_seen = False
_enabled = True
_last_error = None
_last_error_time = 0.0
_metadata_warned = set()


def _diagnostic_error(message):
    global _last_error, _last_error_time
    now = time.monotonic()
    if message != _last_error or now - _last_error_time >= 30:
        print("MannFL AI: " + message)
        _last_error, _last_error_time = message, now


def _read(label, fn, fallback):
    try:
        return fn()
    except Exception as exc:
        if label not in _metadata_warned:
            print("MannFL AI: metadata %s unavailable: %s: %s" % (label, type(exc).__name__, exc))
            _metadata_warned.add(label)
        return fallback


def _send(force=False):
    global _last_send, _last_error
    now = time.monotonic()
    if not force and now - _last_send < INTERVAL:
        return
    _last_send = now
    stage = "collecting metadata"
    sock = None
    try:
        import general, transport, channels, mixer, ui
        payload = {
            "source": "MannFLAI_FLStudio",
            "fl_version": str(_read("FL version", lambda: ui.getVersion(5), "unknown")),
            "project_title": str(_read("project title", lambda: general.getProjectTitle(), "")),
            "playing": bool(_read("playback", lambda: transport.isPlaying(), False)),
            "channel_count": int(_read("channels", lambda: channels.channelCount(1), 0)),
            "mixer_track_count": int(_read("mixer tracks", lambda: mixer.getTrackCount(), 0)),
            "script_api_version": str(_read("script API", lambda: general.getVersion(), "unknown")),
        }
        body = json.dumps(payload).encode("utf-8")
        request = ("POST /api/v1/fl/heartbeat HTTP/1.1\r\nHost: 127.0.0.1:8765\r\n"
                   "Content-Type: application/json\r\nConnection: close\r\n"
                   "Content-Length: %d\r\n\r\n" % len(body)).encode("ascii") + body
        stage = "connecting to local bridge"
        sock = socket.create_connection((HOST, PORT), timeout=TIMEOUT)
        sock.settimeout(TIMEOUT)
        stage = "sending heartbeat"
        sock.sendall(request)
        stage = "reading bridge response"
        chunks = []
        while True:
            chunk = sock.recv(4096)
            if not chunk:
                break
            chunks.append(chunk)
            if sum(map(len, chunks)) > 16384:
                raise ValueError("bridge response too large")
        response = b"".join(chunks)
        headers, separator, response_body = response.partition(b"\r\n\r\n")
        status_line = headers.split(b"\r\n", 1)[0].decode("ascii", "replace")
        if not separator or len(status_line.split()) < 2 or status_line.split()[1] != "200":
            raise ValueError("HTTP response %s; body: %s" %
                             (status_line, response_body[:512].decode("utf-8", "replace")))
        result = json.loads(response_body.decode("utf-8"))
        if result.get("received") is not True:
            raise ValueError("bridge did not acknowledge heartbeat")
        if _last_error is not None:
            print("MannFL AI: heartbeat recovered (HTTP 200, received=true).")
        elif force:
            print("MannFL AI: startup heartbeat accepted (HTTP 200, received=true).")
        _last_error = None
    except Exception as exc:
        _diagnostic_error("%s failed: %s: %s" % (stage, type(exc).__name__, exc))
    finally:
        if sock is not None:
            try:
                sock.close()
            except OSError as exc:
                _diagnostic_error("socket close failed: %s" % exc)


def OnInit():
    global _enabled, _idle_seen
    _enabled, _idle_seen = True, False
    print("MannFL AI: controller loaded; attempting startup heartbeat to 127.0.0.1:8765.")
    _send(force=True)


def OnIdle():
    global _idle_seen
    if _enabled:
        if not _idle_seen:
            print("MannFL AI: OnIdle callback received; periodic heartbeat enabled.")
            _idle_seen = True
        _send()


def OnDeInit():
    global _enabled
    _enabled = False
    print("MannFL AI: controller unloaded.")
