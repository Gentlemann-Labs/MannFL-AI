"""MannFL AI local bridge with Gemini chat and FL Studio heartbeat."""
import argparse, json, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from .ai import AIConfigurationError, AIProviderError, generate_reply, get_model, get_provider, is_configured

MAX_BODY, MAX_TEXT, MAX_HISTORY = 24 * 1024, 4000, 12
WEB = Path(__file__).parent / "web" / "index.html"
SESSIONS = {}
FL_STATE = {"last_seen": 0.0, "data": None}

def fl_status():
    age = time.time() - FL_STATE["last_seen"] if FL_STATE["last_seen"] else None
    connected = age is not None and age <= 8.0
    return {"connected": connected, "last_seen_seconds_ago": round(age, 1) if age is not None else None,
            "integration": "Image-Line MIDI scripting (read-only handshake)",
            "data": FL_STATE["data"] if connected else None}

def context():
    status = fl_status()
    return {"schema_version":"1.4","application":"MannFL AI","bridge_status":"running",
            "ai_provider":get_provider(),"ai_configured":is_configured(),"model":get_model(),
            "model_runtime":"Google Gemini API (cloud)",
            "daw":{"name":"FL Studio","connection_status":"connected" if status["connected"] else "not_connected"},
            "fl_studio":status,"project":status["data"].get("project") if status["connected"] else None,
            "capabilities":{"ai_chat":True,"fl_studio_handshake":True,
            "read_project_metadata":bool(status["connected"]),"project_reading":False,
            "midi_generation":False,"midi_write_back":False,"playlist_modification":False,
            "plugin_control":False,"project_modification":False}}

def validate_message(payload):
    if not isinstance(payload,dict): raise ValueError("Request body must be a JSON object.")
    message=payload.get("text")
    if not isinstance(message,str): raise ValueError("The 'text' field must be a string.")
    message=message.strip()
    if not message: raise ValueError("Message cannot be empty.")
    if len(message)>MAX_TEXT: raise ValueError(f"Message must be {MAX_TEXT} characters or fewer.")
    sid=payload.get("session_id","default")
    if not isinstance(sid,str) or not sid.strip() or len(sid)>100: raise ValueError("Invalid session_id.")
    return message,sid.strip()

class Handler(BaseHTTPRequestHandler):
    server_version="MannFLAI-Bridge/0.5"
    def send_json(self,status,payload):
        body=json.dumps(payload,ensure_ascii=False).encode()
        self.send_response(status); self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(body))); self.send_header("Cache-Control","no-store")
        self.end_headers(); self.wfile.write(body)
    def read_body(self,limit=MAX_BODY):
        try: size=int(self.headers.get("Content-Length","0"))
        except ValueError: raise ValueError("Invalid Content-Length.")
        if size<=0 or size>limit: raise ValueError("Request body is empty or too large.")
        return json.loads(self.rfile.read(size).decode("utf-8"))
    def do_GET(self):
        path=urlparse(self.path).path
        if path=="/":
            try: body=WEB.read_bytes()
            except OSError: self.send_json(500,{"error":"Dashboard is unavailable."}); return
            self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(body))); self.send_header("Cache-Control","no-store")
            self.end_headers(); self.wfile.write(body)
        elif path=="/health":
            self.send_json(200,{"status":"ok","application":"MannFL AI","bridge_version":"0.5.0",
                "ai_provider":get_provider(),"model":get_model(),"fl_studio_connected":fl_status()["connected"]})
        elif path=="/api/v1/context": self.send_json(200,context())
        elif path=="/api/v1/fl/status": self.send_json(200,fl_status())
        else: self.send_json(404,{"error":"Endpoint not found."})
    def do_POST(self):
        path=urlparse(self.path).path
        if "application/json" not in self.headers.get("Content-Type","").lower():
            self.send_json(415,{"error":"Content-Type must be application/json."}); return
        if path=="/api/v1/fl/heartbeat":
            try:
                p=self.read_body(8192)
                if not isinstance(p,dict) or p.get("source")!="MannFLAI_FLStudio":
                    raise ValueError("Unrecognized FL Studio integration payload.")
                data={"fl_version":str(p.get("fl_version",""))[:80],
                      "project":{"title":str(p.get("project_title",""))[:240]} if p.get("project_title") else None,
                      "playing":bool(p.get("playing",False)),
                      "channel_count":max(0,min(int(p.get("channel_count",0)),1000)),
                      "mixer_track_count":max(0,min(int(p.get("mixer_track_count",0)),1000)),
                      "script_api_version":str(p.get("script_api_version",""))[:40]}
            except (UnicodeDecodeError,json.JSONDecodeError,ValueError,TypeError) as e:
                self.send_json(400,{"error":str(e)}); return
            FL_STATE["last_seen"]=time.time(); FL_STATE["data"]=data
            self.send_json(200,{"status":"connected","received":True}); return
        if path!="/api/v1/message": self.send_json(404,{"error":"Endpoint not found."}); return
        try: payload=self.read_body(); message,sid=validate_message(payload)
        except (UnicodeDecodeError,json.JSONDecodeError,ValueError) as e:
            self.send_json(400,{"error":str(e)}); return
        history=SESSIONS.setdefault(sid,[])
        try: answer=generate_reply((history+[{"role":"user","content":message}])[-MAX_HISTORY:])
        except AIConfigurationError as e: self.send_json(503,{"error":str(e),"code":"gemini_configuration_error"}); return
        except AIProviderError as e: self.send_json(502,{"error":str(e),"code":"gemini_api_error"}); return
        history.extend([{"role":"user","content":message},{"role":"assistant","content":answer}])
        SESSIONS[sid]=history[-MAX_HISTORY:]
        self.send_json(200,{"status":"ok","reply":answer,"model":get_model(),"provider":get_provider()})
    def log_message(self,fmt,*args): print("[MannFL AI] "+fmt%args)

def run_server(port=8765):
    if not 1<=port<=65535: raise ValueError("Port must be between 1 and 65535.")
    server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    print(f"MannFL AI running at http://127.0.0.1:{port} | Gemini: {get_model()} | FL Studio: waiting")
    print("Local bridge binds only to 127.0.0.1. Press Ctrl+C to stop.")
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nStopping MannFL AI...")
    finally: server.server_close()

def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--port",type=int,default=8765)
    run_server(parser.parse_args().port)
if __name__=="__main__": main()
