"""MIDI protocol tests with a simulated FL Studio controller and companion."""
import importlib.util
from pathlib import Path
import sys
import time
import types
import unittest
from unittest.mock import patch

from mannfl_ai.midi_bridge import MidiBridge, PREFIX

SCRIPT = Path(__file__).resolve().parents[1] / "integrations/fl-studio/MannFLAI/device_MannFLAI.py"


class HeartbeatTests(unittest.TestCase):
    def setUp(self):
        self.output = []
        modules = {
            "device": types.SimpleNamespace(isAssigned=lambda: True, getPortNumber=lambda: 10,
                                            midiOutSysex=self.output.append),
            "general": types.SimpleNamespace(getVersion=lambda: 45),
            "transport": types.SimpleNamespace(isPlaying=lambda: 1),
            "channels": types.SimpleNamespace(channelCount=lambda flag: 4),
            "mixer": types.SimpleNamespace(getTrackCount=lambda: 125),
            "patterns": types.SimpleNamespace(patternCount=lambda: 1, getPatternName=lambda index: "Intro"),
            "plugins": types.SimpleNamespace(getPluginName=lambda *args: "FLEX"),
            "playlist": types.SimpleNamespace(trackCount=lambda: 5, getTrackName=lambda i: "Track %s" % i, isTrackMuted=lambda i: False),
        }
        self.patch = patch.dict(sys.modules, modules)
        self.patch.start()
        spec = importlib.util.spec_from_file_location("controller_under_test", SCRIPT)
        self.script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.script)
        self.bridge = MidiBridge()

    def tearDown(self):
        self.patch.stop()

    def test_poll_response_and_expiry(self):
        event = types.SimpleNamespace(status=0xBF, data1=119, data2=31, handled=False)
        self.bridge.pending = 31
        self.script.OnMidiMsg(event)
        self.assertTrue(event.handled)
        self.assertEqual(self.output[0][0], 0xF0)
        self.assertEqual(self.output[0][-1], 0xF7)
        response = types.SimpleNamespace(type="sysex", data=self.output[0][1:-1])
        self.assertTrue(self.bridge._accept(response))
        status = self.bridge.status()
        self.assertTrue(status["connected"])
        self.assertEqual(status["data"]["script_api_version"], "45")
        self.assertEqual(status["data"]["channel_count"], 4)
        self.assertEqual(status["data"]["mixer_track_count"], 125)
        self.bridge.last_seen = time.monotonic() - 9
        self.assertFalse(self.bridge.status()["connected"])

    def test_unrelated_midi_does_not_trigger_response(self):
        event = types.SimpleNamespace(status=0x90, data1=119, data2=1, handled=False)
        self.script.OnMidiMsg(event)
        self.assertFalse(event.handled)
        self.assertEqual(self.output, [])

    def test_invalid_or_unsolicited_response_is_ignored(self):
        self.bridge.pending = 7
        wrong_nonce = types.SimpleNamespace(type="sysex", data=PREFIX + (8, 45, 1, 0, 4, 0, 125))
        self.assertFalse(self.bridge._accept(wrong_nonce))
        self.assertFalse(self.bridge._accept(types.SimpleNamespace(type="sysex", data=(1, 2))))
        self.assertFalse(self.bridge.status()["connected"])

    def test_port_matching_is_unambiguous(self):
        self.assertEqual(self.bridge._port(["MannFL AI Return 0"], "MannFL AI Return"), "MannFL AI Return 0")
        with self.assertRaises(RuntimeError):
            self.bridge._port(["MannFL AI Return 0", "MannFL AI Return 1"], "MannFL AI Return")

    def test_missing_output_does_not_report_success(self):
        self.script.device.isAssigned = lambda: False
        self.script.OnMidiMsg(types.SimpleNamespace(status=0xBF, data1=119, data2=1, handled=False))
        self.assertEqual(self.output, [])
        self.assertFalse(self.bridge.status()["connected"])

    def test_snapshot_response_is_correlated_and_bounded(self):
        self.script.general.getProjectTitle = lambda: "Demo"
        self.script.mixer.getCurrentTempo = lambda: 128.0
        self.script.channels.getChannelName = lambda index, global_index: "Piano"
        self.bridge.snapshot_request = {"id": 7, "sent": True}
        event = types.SimpleNamespace(status=0xBF, data1=118, data2=7, handled=False)
        self.script.OnMidiMsg(event)
        self.assertTrue(event.handled)
        self.assertLess(len(self.output[0]), 900)
        msg = types.SimpleNamespace(type="sysex", data=self.output[0][1:-1])
        self.assertTrue(self.bridge._accept(msg))
        self.assertEqual(self.bridge.snapshot_result["title"], "Demo")
        self.assertEqual(self.bridge.snapshot_result["tempo"], 128.0)
        self.assertEqual(self.bridge.snapshot_result["channels"][0]["plugin"], "FLEX")

    def test_pages_capture_channel_and_playlist_metadata(self):
        self.script.channels.getChannelName = lambda i, global_index: "Channel %s" % i
        self.script.channels.getTargetFxTrack = lambda i, global_index: i
        self.script.OnMidiMsg(types.SimpleNamespace(status=0xBF, data1=117, data2=1, handled=False))
        self.script.OnMidiMsg(types.SimpleNamespace(status=0xBF, data1=116, data2=33, handled=False))
        self.bridge.page_request = {"kind":116,"page":1,"token":33,"sent":True}
        msg=types.SimpleNamespace(type="sysex",data=self.output[-1][1:-1])
        self.assertTrue(self.bridge._accept(msg))
        self.assertEqual(self.bridge.page_result["items"][0]["name"], "Track 5")
        self.assertEqual(self.bridge.page_result["total"], 5)

    def test_full_scan_collects_all_pages_and_reports_partial(self):
        def page(kind,index,timeout):
            sizes={114:(9,4),115:(2,1),116:(5,4),113:(7,4)}
            total,size=sizes[kind]
            return {"kind":kind,"page":index,"total":total,
                    "items":[{"index": i} for i in range(index*size,min(index*size+size,total))]}
        with patch.object(self.bridge,'_capture_summary',return_value={'tempo':120}), patch.object(self.bridge,'_capture_page',side_effect=page):
            result=self.bridge.capture_snapshot()
        self.assertEqual(len(result['channels']),9)
        self.assertEqual(len(result['mixer_tracks']),2)
        self.assertEqual(len(result['playlist_tracks']),5)
        self.assertEqual(len(result['patterns']),7)
        self.assertTrue(result['coverage']['channels']['complete'])
        with patch.object(self.bridge,'_capture_summary',return_value={}), patch.object(self.bridge,'_capture_page',side_effect=RuntimeError('offline')):
            result=self.bridge.capture_snapshot()
        self.assertFalse(result['coverage']['channels']['complete'])
        self.assertEqual(result['coverage']['channels']['reason'],'offline')

    def test_worker_polls_and_consumes_reply(self):
        from collections import deque
        queue = deque()
        self.script.device.midiOutSysex = lambda raw: queue.append(
            types.SimpleNamespace(type="sysex", data=raw[1:-1]))

        class FakePort:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def iter_pending(self):
                while queue:
                    yield queue.popleft()
            def send(port_self, message):
                self.script.OnMidiMsg(types.SimpleNamespace(
                    status=0xBF, data1=message.control,
                    data2=message.value, handled=False))

        class FakeBackend:
            def get_input_names(self): return ["MannFL AI Return 0"]
            def get_output_names(self): return ["MannFL AI Virtual Port 1"]
            def open_input(self, name): return FakePort()
            def open_output(self, name): return FakePort()
            def Message(self, kind, **kwargs): return types.SimpleNamespace(**kwargs)

        worker = MidiBridge(backend=FakeBackend())
        worker.start()
        try:
            limit = time.monotonic() + 1
            while not worker.status()["connected"] and time.monotonic() < limit:
                time.sleep(0.01)
            self.assertTrue(worker.status()["connected"], worker.status())
        finally:
            worker.stop()

    def test_worker_round_trip_complete_project_scan(self):
        from collections import deque
        queue=deque()
        self.script.device.midiOutSysex=lambda raw: queue.append(types.SimpleNamespace(type='sysex',data=raw[1:-1]))
        self.script.general.getProjectTitle=lambda:'Demo'
        self.script.channels.channelCount=lambda flag:5
        self.script.channels.getChannelName=lambda i, global_index:'Channel %s'%i
        self.script.channels.getTargetFxTrack=lambda i, global_index:i
        self.script.mixer.getTrackCount=lambda:2
        self.script.mixer.getTrackName=lambda i:'Mixer %s'%i
        self.script.mixer.getTrackVolume=lambda i:0.5
        self.script.mixer.getTrackPan=lambda i:0.0
        self.script.mixer.getCurrentTempo=lambda:120.0
        sys.modules['plugins'].isValid=lambda i, slot: slot==0
        class Port:
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def iter_pending(self):
                while queue: yield queue.popleft()
            def send(port_self,msg):
                self.script.OnMidiMsg(types.SimpleNamespace(status=0xBF,data1=msg.control,data2=msg.value,handled=False))
        class Backend:
            def get_input_names(self): return ['MannFL AI Return']
            def get_output_names(self): return ['MannFL AI Virtual Port']
            def open_input(self,name): return Port()
            def open_output(self,name): return Port()
            def Message(self,kind,**kwargs): return types.SimpleNamespace(**kwargs)
        worker=MidiBridge(Backend()); worker.start()
        try:
            limit=time.monotonic()+2
            while not worker.status()['connected'] and time.monotonic()<limit: time.sleep(.01)
            self.assertTrue(worker.status()['connected'])
            result=worker.capture_snapshot(timeout=2)
            self.assertEqual(len(result['channels']),5)
            self.assertEqual(len(result['mixer_tracks']),3)
            self.assertEqual(len(result['playlist_tracks']),5)
            self.assertTrue(all(x['complete'] for x in result['coverage'].values()))
        finally: worker.stop()

    def test_default_backend_selects_pygame(self):
        selected = []
        fake_mido = types.SimpleNamespace(
            set_backend=selected.append,
            get_output_names=lambda: [],
            get_input_names=lambda: [],
        )
        worker = MidiBridge()
        with patch.dict(sys.modules, {"mido": fake_mido}):
            worker.start()
            limit = time.monotonic() + 1
            while not selected and time.monotonic() < limit:
                time.sleep(0.01)
            worker.stop()
        self.assertEqual(selected, ["mido.backends.pygame"])
