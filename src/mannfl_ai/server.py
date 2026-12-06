"""MannFL AI local bridge with Gemini chat and FL Studio heartbeat."""
import argparse, base64, binascii, json, threading, time, uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from .ai import AIConfigurationError, AIProviderError, generate_reply, get_model, get_provider, is_configured, save_settings
from .midi_bridge import bridge
from .references import list_references, get_reference, save_reference
from .listening import list_outputs, OutputRecorder
from .chats import list_chats, create_chat, get_chat, add_exchange, delete_chat
from .screens import capture_fl_window
from .track_audio import TrackAudioReceiver
from .activity import DashboardLeases

MAX_BODY, MAX_TEXT, MAX_HISTORY = 24 * 1024, 4000, 12
WEB = Path(__file__).parent / "web" / "index.html"
SESSIONS = {}
CHAT_SEND_LOCK = threading.Lock()
INSPECTION_LOCK = threading.Lock()
INSPECTIONS = {}
INSPECTION_TTL = 300
recorder = OutputRecorder(bridge.status)
track_receiver = TrackAudioReceiver()
def fl_status():
    return bridge.status()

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
        elif path=="/api/v1/settings": self.send_json(200,{"configured":is_configured(),"model":get_model()})
        elif path=="/api/v1/fl/status": self.send_json(200,fl_status())
        elif path=="/api/v1/listen/outputs":
            try: self.send_json(200,{"outputs":list_outputs()})
            except (OSError,RuntimeError) as e: self.send_json(503,{"error":str(e)})
        elif path=="/api/v1/listen/status": self.send_json(200,recorder.status())
        elif path=="/api/v1/track-audio/sources": self.send_json(200,{"sources":track_receiver.list_sources(), "error":track_receiver.error})
        elif path=="/api/v1/references":
            try: self.send_json(200,{"references":list_references()})
            except (OSError, ValueError) as e: self.send_json(500,{"error":str(e)})
        elif path=="/api/v1/chats":
            try: self.send_json(200,{"chats":list_chats()})
            except (OSError,ValueError) as e: self.send_json(500,{"error":str(e)})
        elif path=="/api/v1/chat":
            try:
                chat_id=parse_qs(urlparse(self.path).query).get('id',[''])[0]
                chat=get_chat(chat_id)
                if chat is None: self.send_json(404,{"error":"Chat not found"})
                else: self.send_json(200,{"chat":chat})
            except (OSError,ValueError) as e: self.send_json(500,{"error":str(e)})
        else: self.send_json(404,{"error":"Endpoint not found."})
    def do_POST(self):
        path=urlparse(self.path).path
        if "application/json" not in self.headers.get("Content-Type","").lower():
            self.send_json(415,{"error":"Content-Type must be application/json."}); return
        origin = self.headers.get("Origin")
        expected = "http://127.0.0.1:%s" % self.server.server_address[1]
        if origin and origin != expected:
            self.send_json(403,{"error":"Origin is not allowed."}); return
        if path=="/api/v1/app/session":
            try:
                payload=self.read_body()
                if not isinstance(payload,dict): raise ValueError('Expected a JSON object')
                leases=getattr(self.server,'dashboard_leases',None)
                if leases is not None: leases.update(payload.get('token'),payload.get('active'))
                self.send_json(200,{'accepted':True})
            except (UnicodeDecodeError,json.JSONDecodeError,ValueError,TypeError) as exc: self.send_json(400,{'error':str(exc)})
            return
        if path=="/api/v1/app/stop":
            try:
                self.read_body()
                self.send_json(200,{'stopping':True})
                threading.Thread(target=self.server.shutdown, daemon=True, name='MannFL-Shutdown').start()
            except (UnicodeDecodeError,json.JSONDecodeError,ValueError) as exc:
                self.send_json(400,{'error':str(exc)})
            return
        if path=="/api/v1/settings":
            try:
                payload=self.read_body()
                if not isinstance(payload,dict) or set(payload)-{'api_key','model'}:
                    raise ValueError('Invalid settings')
                save_settings(payload.get('api_key'),payload.get('model'))
                self.send_json(200,{'configured':is_configured(),'model':get_model()})
            except (UnicodeDecodeError,json.JSONDecodeError,ValueError,TypeError) as exc:
                self.send_json(400,{'error':str(exc)})
            except OSError:
                self.send_json(500,{'error':'Could not save AI settings on this computer.'})
            return
        if path=="/api/v1/screen/capture":
            try:
                self.read_body()
                self.send_json(200,{"image":capture_fl_window()})
            except (UnicodeDecodeError,json.JSONDecodeError,ValueError) as e: self.send_json(400,{"error":str(e)})
            except (RuntimeError,OSError) as e: self.send_json(503,{"error":str(e)})
            return
        if path=="/api/v1/chat/delete":
            try:
                payload=self.read_body()
                if not isinstance(payload,dict): raise ValueError('Expected a JSON object')
                with CHAT_SEND_LOCK:
                    deleted=delete_chat(payload.get('chat_id'))
                self.send_json(200 if deleted else 404,{'deleted':deleted} if deleted else {'error':'Chat not found'})
            except (UnicodeDecodeError,json.JSONDecodeError,ValueError,TypeError) as e: self.send_json(400,{'error':str(e)})
            except OSError as e: self.send_json(500,{'error':str(e)})
            return
        if path=="/api/v1/chats":
            try:
                p=self.read_body()
                if not isinstance(p,dict): raise ValueError("Expected a JSON object")
                self.send_json(201,{"chat":create_chat(p.get("title"))})
            except (UnicodeDecodeError,json.JSONDecodeError,ValueError) as e: self.send_json(400,{"error":str(e)})
            except OSError as e: self.send_json(500,{"error":str(e)})
            return
        if path=="/api/v1/plugin/inspect":
            try:
                p=self.read_body()
                if not isinstance(p,dict): raise ValueError('Expected a JSON object')
                track,slot=p.get('track'),p.get('slot')
                if type(track) is not int or type(slot) is not int or not 0 <= track <= 127 or not 0 <= slot <= 9: raise ValueError('Select a valid mixer track and effect slot')
                result=bridge.inspect_mixer_plugin(track,slot)
                result['captured_at']=datetime.now(timezone.utc).isoformat()
                inspection_id=uuid.uuid4().hex
                with INSPECTION_LOCK:
                    now=time.monotonic()
                    for key in list(INSPECTIONS):
                        if now-INSPECTIONS[key][0]>INSPECTION_TTL: del INSPECTIONS[key]
                    if len(INSPECTIONS)>=32: del INSPECTIONS[next(iter(INSPECTIONS))]
                    INSPECTIONS[inspection_id]=(now,result)
                self.send_json(200,{'inspection':result, 'inspection_id':inspection_id})
            except (UnicodeDecodeError,json.JSONDecodeError,ValueError,TypeError) as e: self.send_json(400,{'error':str(e)})
            except (RuntimeError,OSError) as e: self.send_json(503,{'error':str(e)})
            return
        if path=="/api/v1/chat/send":
            try:
                p=self.read_body(6*1024*1024)
                if not isinstance(p,dict): raise ValueError("Expected a JSON object")
                question,chat_id=validate_message({"text":p.get("text"),"session_id":p.get("chat_id")})
                focus=p.get('analysis_focus', 'auto')
                if focus not in ('auto','production','mixing','mastering','vocals'): raise ValueError('Invalid analysis focus')
                with CHAT_SEND_LOCK:
                    chat=get_chat(chat_id)
                    if chat is None: raise ValueError("Chat not found")
                    ref_id=p.get('reference_id')
                    if ref_id is not None and (not isinstance(ref_id,str) or len(ref_id)>100): raise ValueError("Invalid reference")
                    ref=get_reference(ref_id) if ref_id else None
                    if ref_id and ref is None: raise ValueError("Reference not found")
                    inspection_id=p.get('inspection_id')
                    inspection=None
                    if inspection_id is not None:
                        if not isinstance(inspection_id,str) or len(inspection_id)!=32: raise ValueError('Invalid plugin inspection')
                        with INSPECTION_LOCK: entry=INSPECTIONS.get(inspection_id)
                        if not entry or time.monotonic()-entry[0]>INSPECTION_TTL: raise ValueError('Plugin inspection expired; inspect the plugin again')
                        inspection=entry[1]
                    include_audio=p.get('include_audio',False)
                    if not isinstance(include_audio,bool): raise ValueError("Invalid audio selection")
                    audio=measurements=None
                    audio_source=p.get('audio_source','windows')
                    if not isinstance(audio_source,str) or len(audio_source)>64: raise ValueError('Invalid audio source')
                    if include_audio:
                        if audio_source == 'windows': audio,measurements=recorder.audio()
                        else: audio,measurements=track_receiver.audio(audio_source)
                    image=p.get('image')
                    if image is not None:
                        if not isinstance(image,dict) or image.get('mime_type')!='image/jpeg' or not isinstance(image.get('data'),str): raise ValueError("Invalid screenshot")
                        binary=base64.b64decode(image['data'],validate=True)
                        if not binary.startswith(b'\xff\xd8\xff') or len(binary)>4*1024*1024: raise ValueError("Invalid or oversized screenshot")
                    history=(chat['messages']+[{"role":"user","content":question}])[-MAX_HISTORY:]
                    reply=generate_reply(history,reference=ref,audio=audio,measurements=measurements,image=image,analysis_focus=focus,plugin_inspection=inspection)
                    attachments=[]
                    if ref: attachments.append('Reference: '+ref['name'])
                    if inspection: attachments.append('Plugin settings inspection')
                    if include_audio: attachments.append('Mixer tap audio (' + audio_source + ')' if audio_source != 'windows' else 'Recorded output audio')
                    if image: attachments.append('Pasted image')
                    updated=add_exchange(chat_id,question,reply,attachments)
                    self.send_json(200,{"chat":updated,"capture":measurements})
            except (UnicodeDecodeError,json.JSONDecodeError,ValueError,binascii.Error,TypeError) as e: self.send_json(400,{"error":str(e)})
            except AIConfigurationError as e: self.send_json(503,{"error":str(e)})
            except (AIProviderError,OSError,RuntimeError) as e: self.send_json(502,{"error":str(e)})
            return
        if path=="/api/v1/listen/measure":
            try:
                self.read_body()
                self.send_json(200,{"capture":recorder.measure()})
            except (ValueError,RuntimeError,UnicodeDecodeError,json.JSONDecodeError) as e: self.send_json(400,{"error":str(e)})
            return
        if path in ("/api/v1/listen/start", "/api/v1/listen/stop", "/api/v1/listen/clear"):
            try:
                p=self.read_body()
                if not isinstance(p,dict): raise ValueError("Expected a JSON object")
                if path.endswith("/start"): recorder.start(p.get("device_id"))
                elif path.endswith("/stop"): recorder.stop()
                else: recorder.clear()
                self.send_json(200,recorder.status())
            except (ValueError,RuntimeError,UnicodeDecodeError,json.JSONDecodeError) as e: self.send_json(400,{"error":str(e)})
            return
        if path=="/api/v1/listen":
            try:
                p=self.read_body()
                if not isinstance(p,dict): raise ValueError("Expected a JSON object")
                question=p.get("text")
                if not isinstance(question,str) or not question.strip() or len(question)>MAX_TEXT: raise ValueError("Enter a question of up to 4000 characters")
                ref_id=p.get("reference_id")
                if ref_id is not None and (not isinstance(ref_id,str) or len(ref_id)>100): raise ValueError("Invalid reference")
                ref=get_reference(ref_id) if ref_id else None
                if ref_id and not ref: raise ValueError("Reference not found")
                audio,details=recorder.audio()
                reply=generate_reply([{"role":"user","content":question.strip()}], reference=ref, audio=audio, measurements=details)
                self.send_json(200,{"reply":reply,"capture":details})
            except (UnicodeDecodeError,json.JSONDecodeError,ValueError,TypeError) as e: self.send_json(400,{"error":str(e)})
            except AIConfigurationError as e: self.send_json(503,{"error":str(e)})
            except (AIProviderError,OSError,RuntimeError) as e: self.send_json(502,{"error":str(e)})
            return
        if path=="/api/v1/snapshot":
            try:
                self.read_body()
                self.send_json(200,{"snapshot":bridge.capture_snapshot()})
            except (UnicodeDecodeError,json.JSONDecodeError,ValueError) as e: self.send_json(400,{"error":str(e)})
            except RuntimeError as e: self.send_json(503,{"error":str(e)})
            return
        if path=="/api/v1/references":
            try:
                payload=self.read_body()
                if not isinstance(payload,dict): raise ValueError("Expected a JSON object")
                snapshot=bridge.capture_snapshot()
                self.send_json(201,{"reference":save_reference(payload.get("name"), snapshot)})
            except (UnicodeDecodeError,json.JSONDecodeError,ValueError) as e: self.send_json(400,{"error":str(e)})
            except (RuntimeError,OSError) as e: self.send_json(503,{"error":str(e)})
            return
        if path=="/api/v1/analyze":
            try:
                p=self.read_body(6*1024*1024)
                if not isinstance(p,dict): raise ValueError("Expected a JSON object")
                question=p.get("text")
                if not isinstance(question,str) or not question.strip() or len(question)>MAX_TEXT: raise ValueError("Enter a question of up to 4000 characters")
                ref_id=p.get("reference_id")
                if ref_id is not None and (not isinstance(ref_id,str) or len(ref_id)>100): raise ValueError("Invalid reference")
                ref=get_reference(ref_id) if ref_id else None
                if ref_id and not ref: raise ValueError("Reference not found")
                audio=p.get("audio")
                if audio is not None:
                    if not isinstance(audio,dict) or audio.get("mime_type") not in ("audio/wav","audio/mpeg") or not isinstance(audio.get("data"),str): raise ValueError("Choose a WAV or MP3 file")
                    binary=base64.b64decode(audio["data"], validate=True)
                    if not binary or len(binary)>4*1024*1024: raise ValueError("Audio must be between 1 byte and 4 MB")
                if ref is None and audio is None: raise ValueError("Select a reference or an audio clip")
                reply=generate_reply([{"role":"user","content":question.strip()}],reference=ref,audio=audio)
                self.send_json(200,{"reply":reply})
            except (UnicodeDecodeError,json.JSONDecodeError,ValueError,binascii.Error,TypeError) as e: self.send_json(400,{"error":str(e)})
            except AIConfigurationError as e: self.send_json(503,{"error":str(e)})
            except (AIProviderError,OSError) as e: self.send_json(502,{"error":str(e)})
            return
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

def run_server(port=8765, managed_by_plugin=False):
    if not 1<=port<=65535: raise ValueError("Port must be between 1 and 65535.")
    server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    server.dashboard_leases=DashboardLeases() if managed_by_plugin else None
    watcher_stop=threading.Event()
    def watch_dashboards():
        while not watcher_stop.wait(1):
            if server.dashboard_leases.should_stop():
                server.shutdown()
                return
    if managed_by_plugin:
        threading.Thread(target=watch_dashboards, name='MannFL-DashboardWatcher', daemon=True).start()
    bridge.start()
    track_receiver.start()
    print(f"MannFL AI running at http://127.0.0.1:{port} | Gemini: {get_model()} | FL Studio: waiting")
    print("Local bridge binds only to 127.0.0.1. Press Ctrl+C to stop.")
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nStopping MannFL AI...")
    finally: watcher_stop.set(); track_receiver.stop(); recorder.stop(); bridge.stop(); server.server_close()

def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--port",type=int,default=8765)
    run_server(parser.parse_args().port)
if __name__=="__main__": main()

