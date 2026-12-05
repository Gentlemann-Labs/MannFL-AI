#name=MannFL AI
"""MannFL AI Phase 2.1: read-only FL Studio heartbeat."""
import json, socket, time
HOST, PORT, INTERVAL, TIMEOUT = "127.0.0.1", 8765, 2.0, 0.15
_last_send = 0.0
_enabled = True

def _safe(fn, fallback):
    try: return fn()
    except Exception: return fallback

def _send():
    global _last_send
    now=time.time()
    if now-_last_send<INTERVAL: return
    _last_send=now
    import general, transport, channels, mixer, ui
    payload={"source":"MannFLAI_FLStudio",
        "fl_version":str(_safe(lambda:ui.getVersion(5),"unknown")),
        "project_title":str(_safe(general.getProjectTitle,"")),
        "playing":bool(_safe(transport.isPlaying,False)),
        "channel_count":int(_safe(lambda:channels.channelCount(1),0)),
        "mixer_track_count":int(_safe(mixer.getTrackCount,0)),
        "script_api_version":str(_safe(general.getVersion,"unknown"))}
    body=json.dumps(payload).encode("utf-8")
    req=("POST /api/v1/fl/heartbeat HTTP/1.1\r\nHost: 127.0.0.1:8765\r\n"
         "Content-Type: application/json\r\nConnection: close\r\n"
         "Content-Length: %d\r\n\r\n"%len(body)).encode("ascii")+body
    sock=None
    try:
        sock=socket.create_connection((HOST,PORT),timeout=TIMEOUT)
        sock.settimeout(TIMEOUT); sock.sendall(req); sock.recv(256)
    except Exception: pass
    finally:
        if sock:
            try: sock.close()
            except Exception: pass

def OnInit():
    global _enabled
    _enabled=True
    print("MannFL AI: controller loaded; looking for local bridge at 127.0.0.1:8765.")

def OnIdle():
    if _enabled: _send()

def OnDeInit():
    global _enabled
    _enabled=False
    print("MannFL AI: controller unloaded.")
