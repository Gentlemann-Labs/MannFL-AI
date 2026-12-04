"""Local desktop companion bridge with Google Gemini cloud chat."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from .ai import AIConfigurationError, AIProviderError, generate_reply, get_model, get_provider

MAX_BODY = 24 * 1024
MAX_TEXT = 4000
MAX_HISTORY = 12
WEB = Path(__file__).parent / "web" / "index.html"
SESSIONS = {}


def context():
    return {
        "schema_version": "1.3",
        "application": "MannFL AI",
        "bridge_status": "running",
        "ai_provider": get_provider(),
        "ai_configured": True,
        "model": get_model(),
        "model_runtime": "Google Gemini API (cloud)",
        "daw": {"name": "FL Studio", "connection_status": "not_connected"},
        "project": None,
        "capabilities": {
            "ai_chat": True,
            "project_reading": False,
            "midi_generation": False,
            "project_modification": False,
        },
    }


def validate_message(payload):
    if not isinstance(payload, dict):
        raise ValueError("Request body must be a JSON object.")
    message = payload.get("text")
    if not isinstance(message, str):
        raise ValueError("The 'text' field must be a string.")
    message = message.strip()
    if not message:
        raise ValueError("Message cannot be empty.")
    if len(message) > MAX_TEXT:
        raise ValueError(f"Message must be {MAX_TEXT} characters or fewer.")
    session_id = payload.get("session_id", "default")
    if not isinstance(session_id, str) or not session_id.strip() or len(session_id) > 100:
        raise ValueError("Invalid session_id.")
    return message, session_id.strip()


class Handler(BaseHTTPRequestHandler):
    server_version = "MannFLAI-Bridge/0.4"

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            try:
                body = WEB.read_bytes()
            except OSError:
                self.send_json(500, {"error": "Dashboard is unavailable."})
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        elif path == "/health":
            self.send_json(200, {
                "status": "ok",
                "application": "MannFL AI",
                "bridge_version": "0.4.0",
                "ai_provider": get_provider(),
                "model": get_model(),
            })
        elif path == "/api/v1/context":
            self.send_json(200, context())
        else:
            self.send_json(404, {"error": "Endpoint not found."})

    def do_POST(self):
        if urlparse(self.path).path != "/api/v1/message":
            self.send_json(404, {"error": "Endpoint not found."})
            return
        if "application/json" not in self.headers.get("Content-Type", "").lower():
            self.send_json(415, {"error": "Content-Type must be application/json."})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json(400, {"error": "Invalid Content-Length."})
            return
        if size <= 0 or size > MAX_BODY:
            self.send_json(413, {"error": "Request body is empty or too large."})
            return
        try:
            payload = json.loads(self.rfile.read(size).decode("utf-8"))
            message, session_id = validate_message(payload)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            self.send_json(400, {"error": str(exc)})
            return

        history = SESSIONS.setdefault(session_id, [])
        candidate_history = history + [{"role": "user", "content": message}]
        try:
            answer = generate_reply(candidate_history[-MAX_HISTORY:])
        except AIConfigurationError as exc:
            self.send_json(503, {"error": str(exc), "code": "gemini_configuration_error"})
            return
        except AIProviderError as exc:
            self.send_json(502, {"error": str(exc), "code": "gemini_api_error"})
            return

        history.extend([{"role": "user", "content": message}, {"role": "assistant", "content": answer}])
        SESSIONS[session_id] = history[-MAX_HISTORY:]
        self.send_json(200, {
            "status": "ok",
            "reply": answer,
            "model": get_model(),
            "provider": get_provider(),
        })

    def log_message(self, fmt, *args):
        print("[MannFL AI] " + fmt % args)


def run_server(port=8765):
    if not 1 <= port <= 65535:
        raise ValueError("Port must be between 1 and 65535.")
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"MannFL AI is running at http://127.0.0.1:{port}")
    print(f"AI runtime: Google Gemini cloud API ({get_model()})")
    print("The desktop bridge runs locally; model inference is performed by Google.")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping MannFL AI...")
    finally:
        server.server_close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    run_server(parser.parse_args().port)


if __name__ == "__main__":
    main()
