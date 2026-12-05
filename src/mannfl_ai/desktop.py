"""Launch MannFL AI in a dedicated Windows desktop window."""
from __future__ import annotations

import threading
import time
from http.server import ThreadingHTTPServer

from .server import Handler, recorder
from .midi_bridge import bridge


def main():
    try:
        import webview
    except ImportError as exc:
        raise SystemExit(
            'Desktop support is optional. Install it with: py -m pip install -e ".[desktop]"'
        ) from exc

    server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    bridge.start()
    thread = threading.Thread(target=server.serve_forever, name="MannFLAI-HTTP", daemon=True)
    thread.start()
    time.sleep(0.15)

    try:
        webview.create_window(
            "MannFL AI",
            "http://127.0.0.1:8765",
            width=430,
            height=820,
            min_size=(340, 520),
            text_select=True,
        )
        webview.start()
    finally:
        recorder.stop()
        bridge.stop()
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
