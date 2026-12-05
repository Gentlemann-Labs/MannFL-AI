"""Exercise the controller script with simulated FL modules and a real local bridge."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import threading
import types
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.request import Request, urlopen

from mannfl_ai.server import Handler, FL_STATE, fl_status

SCRIPT = Path(__file__).resolve().parents[1] / "integrations/fl-studio/MannFLAI/device_MannFLAI.py"


def module(**functions):
    return types.SimpleNamespace(**functions)


class HeartbeatTests(unittest.TestCase):
    def setUp(self):
        FL_STATE.update(last_seen=0.0, data=None)
        spec = importlib.util.spec_from_file_location("controller_under_test", SCRIPT)
        self.script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.script)
        self.modules = {
            "general": module(getVersion=lambda: 45, getProjectTitle=lambda: "Test project"),
            "ui": module(getVersion=lambda mode: "FL Studio test"),
            "transport": module(isPlaying=lambda: True),
            "channels": module(channelCount=lambda flag: 4),
            "mixer": module(getTrackCount=lambda: 125),
        }
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.script.PORT = self.server.server_address[1]

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        FL_STATE.update(last_seen=0.0, data=None)

    def test_startup_and_periodic_heartbeat_reach_bridge(self):
        output = io.StringIO()
        with patch.dict(sys.modules, self.modules), contextlib.redirect_stdout(output):
            self.script.OnInit()
            self.script._last_send = 0
            self.script.OnIdle()
        self.assertTrue(fl_status()["connected"])
        self.assertEqual(fl_status()["data"]["script_api_version"], "45")
        self.assertEqual(fl_status()["data"]["project"]["title"], "Test project")
        self.assertIn("startup heartbeat accepted", output.getvalue())
        self.assertIn("OnIdle callback received", output.getvalue())
        FL_STATE["last_seen"] -= 9
        self.assertFalse(fl_status()["connected"])

    def test_unavailable_bridge_is_reported(self):
        self.server.shutdown()
        self.server.server_close()
        output = io.StringIO()
        with patch.dict(sys.modules, self.modules), contextlib.redirect_stdout(output):
            self.script.OnInit()
        self.assertIn("connecting to local bridge failed", output.getvalue())
        self.assertFalse(fl_status()["connected"])

    def test_bad_payload_does_not_connect(self):
        body = json.dumps({"source": "wrong"}).encode()
        req = Request("http://127.0.0.1:%d/api/v1/fl/heartbeat" % self.script.PORT,
                      data=body, headers={"Content-Type": "application/json"})
        from urllib.error import HTTPError
        with self.assertRaises(HTTPError) as err:
            urlopen(req)
        self.assertEqual(err.exception.code, 400)
        self.assertFalse(fl_status()["connected"])
