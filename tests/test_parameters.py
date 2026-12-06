import importlib.util
from collections import deque
from pathlib import Path
import sys
import time
import types
import unittest
from unittest.mock import patch
from mannfl_ai.midi_bridge import MidiBridge

SCRIPT = Path(__file__).resolve().parents[1] / 'integrations/fl-studio/MannFLAI/device_MannFLAI.py'

class ParameterScanTests(unittest.TestCase):
    def test_full_roundtrip_and_unsupported_display(self):
        queue = deque()
        fake_plugins = types.SimpleNamespace(
            isValid=lambda track, slot: track == 5 and slot == 2,
            getPluginName=lambda track, slot: 'Equalizer',
            getParamCount=lambda track, slot: 9,
            getParamName=lambda index, track, slot: 'Freq 🎹' if index == 0 else 'Parameter %s' % index,
            getParamValue=lambda index, track, slot: index / 10,
            getParamValueString=lambda index, track, slot: '250 Hz' if index == 0 else None)
        device = types.SimpleNamespace(isAssigned=lambda: True, getPortNumber=lambda: 10,
                        midiOutSysex=lambda raw: queue.append(types.SimpleNamespace(type='sysex', data=raw[1:-1])))
        modules = {'device':device, 'plugins':fake_plugins,
                   'general':types.SimpleNamespace(getVersion=lambda:45),
                   'channels':types.SimpleNamespace(channelCount=lambda x:3),
                   'mixer':types.SimpleNamespace(getTrackCount=lambda:10),
                   'transport':types.SimpleNamespace(isPlaying=lambda:False),
                   'playlist':types.SimpleNamespace(), 'patterns':types.SimpleNamespace()}
        with patch.dict(sys.modules, modules):
            spec = importlib.util.spec_from_file_location('param_controller', SCRIPT)
            controller = importlib.util.module_from_spec(spec); spec.loader.exec_module(controller)
            class Port:
                def __enter__(self): return self
                def __exit__(self, *args): return False
                def iter_pending(self):
                    while queue: yield queue.popleft()
                def send(self, msg):
                    controller.OnMidiMsg(types.SimpleNamespace(status=0xbf, data1=msg.control, data2=msg.value, handled=False))
            class Backend:
                def get_input_names(self): return ['MannFL AI Return']
                def get_output_names(self): return ['MannFL AI Virtual Port']
                def open_input(self, name): return Port()
                def open_output(self, name): return Port()
                def Message(self, kind, **kwargs): return types.SimpleNamespace(**kwargs)
            bridge = MidiBridge(Backend()); bridge.start()
            try:
                limit=time.monotonic()+2
                while not bridge.status()['connected'] and time.monotonic()<limit: time.sleep(.01)
                self.assertTrue(bridge.status()['connected'])
                result=bridge.inspect_mixer_plugin(5,2,timeout=2)
                self.assertTrue(result['coverage']['complete'])
                self.assertEqual(result['plugin_name'],'Equalizer')
                self.assertEqual(result['slot_display'],3)
                self.assertEqual(len(result['parameters']),9)
                self.assertEqual(result['parameters'][0]['display_value'],'250 Hz')
                self.assertEqual(result['parameters'][1]['normalized_value'],.1)
                self.assertIsNone(result['parameters'][1]['display_value'])
                invalid=bridge.inspect_mixer_plugin(5,3,timeout=2)
                self.assertFalse(invalid['coverage']['complete'])
                self.assertIn('No plugin', invalid['coverage']['reason'])
            finally: bridge.stop()

    def test_partial_if_identity_changes_and_input_validation(self):
        bridge=MidiBridge(); bridge.last_seen=time.monotonic()
        def page(kind, n, timeout, track, slot):
            return {'kind':kind,'page':n,'track':track,'slot':slot,'total':8,'plugin_name':'Old' if n==0 else 'New',
                    'items':[{'index':n*4+i} for i in range(4)]}
        with patch.object(bridge, '_capture_page', side_effect=page):
            result=bridge.inspect_mixer_plugin(1,0)
            self.assertFalse(result['coverage']['complete'])
            self.assertEqual(result['coverage']['returned'],4)
            self.assertIn('changed',result['coverage']['reason'])
        for track,slot in ((128,0), (0,10), (True,0),(-1,0)):
            with self.assertRaises(ValueError): bridge.inspect_mixer_plugin(track,slot)

    def test_timeout_returns_partial(self):
        bridge=MidiBridge(); bridge.last_seen=time.monotonic()
        with patch.object(bridge,'_capture_page',side_effect=RuntimeError('timeout')):
            result=bridge.inspect_mixer_plugin(0,0)
            self.assertFalse(result['coverage']['complete'])
            self.assertEqual(result['coverage']['reason'],'timeout')

if __name__ == '__main__': unittest.main()
