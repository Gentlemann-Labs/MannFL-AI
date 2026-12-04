"""Local-only HTTP bridge prototype. No FL Studio or AI integration yet."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

MAX_BODY = 16 * 1024
MAX_TEXT = 2000
WEB = Path(__file__).parent / "web" / "index.html"


def context():
    return {
        "schema_version": "1.0",
        "application": "MannFL AI",
        "bridge_status": "running",
        "daw": {"name": "FL Studio", "connection_status": "not_connected"},
        "project": None,
        "capabilities": {
            "project_reading": False,
            "midi_generation": False,
            "ai_provider": False,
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
    return message


class Handler(BaseHTTPRequestHandler):
    server_version = "MannFLAI-Bridge/0.1"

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
                "status": "ok", "application": "MannFL AI", "bridge_version": "0.1.0"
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
            message = validate_message(payload)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            self.send_json(400, {"error": str(exc)})
            return
        self.send_json(200, {
            "status": "received",
            "message": message,
            "reply": "MannFL AI received your message. AI responses are not enabled in this prototype."
        })

    def log_message(self, fmt, *args):
        print("[MannFL AI] " + fmt % args)


def run_server(port=8765):
    if not 1 <= port <= 65535:
        raise ValueError("Port must be between 1 and 65535.")
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"MannFL AI is running at http://127.0.0.1:{port}")
    print("Local computer only. Press Ctrl+C to stop.")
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
