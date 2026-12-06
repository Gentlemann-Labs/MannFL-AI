import base64
import io
import json
import threading
import time
import unittest
import wave
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import numpy as np
from mannfl_ai import listening, server

class Recorder:
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def record(self, numframes):
        time.sleep(0.02)
        return np.full((numframes, 2), 0.2, dtype=np.float32)

class Device:
    id='speaker-1'
    name='Speakers'
    isloopback=True
    def recorder(self, **kwargs): return Recorder()

class Soundcard:
    def all_microphones(self, include_loopback=False): return [Device()]

class ListeningTests(unittest.TestCase):
    def test_recorder_waits_for_playback_and_keeps_audio_in_memory(self):
        playback={'connected':True,'data':{'playing':False}}
        recorder=listening.OutputRecorder(lambda: playback)
        with patch.object(listening,'_backend',return_value=(Soundcard(),np)):
            self.assertEqual(listening.list_outputs(), [{'id':'speaker-1','name':'Speakers'}])
            recorder.start('speaker-1')
            try:
                time.sleep(0.05)
                self.assertEqual(recorder.status()['seconds_buffered'],0)
                playback['data']['playing']=True
                limit=time.monotonic()+1
                while not recorder.status()['seconds_buffered'] and time.monotonic()<limit:
                    time.sleep(0.01)
                self.assertTrue(recorder.status()['seconds_buffered'])
                audio, details=recorder.audio()
                with wave.open(io.BytesIO(base64.b64decode(audio['data'])),'rb') as wav:
                    self.assertEqual(wav.getframerate(),44100)
                    self.assertEqual(wav.getnchannels(),2)
                self.assertAlmostEqual(details['sample_peak_dbfs'],-14.0,places=1)
            finally: recorder.stop()
            recorder.clear()
            with self.assertRaises(ValueError): recorder.audio()

    def test_http_sends_buffered_audio_to_provider(self):
        app=ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
        thread=threading.Thread(target=app.serve_forever,daemon=True); thread.start()
        url='http://127.0.0.1:%s/api/v1/listen'%app.server_address[1]
        def post(): return Request(url,data=json.dumps({'text':'How does it sound?'}).encode(),headers={'Content-Type':'application/json'})
        try:
            audio={'mime_type':'audio/wav','data':'YXVkaW8='}
            with patch.object(server.recorder,'audio',return_value=(audio,{'sample_peak_dbfs':-14.0,'duration_seconds':10})), patch.object(server,'generate_reply',return_value='Feedback') as provider:
                with urlopen(post()) as response: self.assertEqual(json.load(response)['reply'],'Feedback')
                self.assertEqual(provider.call_args.kwargs['audio'],audio)
                self.assertEqual(provider.call_args.kwargs['measurements']['sample_peak_dbfs'], -14.0)
            with patch.object(server.recorder,'audio',side_effect=ValueError('No audio')), patch.object(server,'generate_reply') as provider:
                with self.assertRaises(HTTPError) as error: urlopen(post())
                self.assertEqual(error.exception.code,400)
                provider.assert_not_called()
        finally:
            app.shutdown(); app.server_close(); thread.join()

    def test_mix_metrics_for_known_sine_and_stereo(self):
        time_axis=np.arange(listening.RATE)/listening.RATE
        tone=0.5*np.sin(2*np.pi*1000*time_axis)
        metrics=listening.measure_mix(np.column_stack((tone,tone)),np)
        self.assertAlmostEqual(metrics['sample_peak_dbfs'],-6.0,places=1)
        self.assertAlmostEqual(metrics['stereo_rms_dbfs'],-9.0,places=1)
        self.assertAlmostEqual(metrics['left_right_correlation'],1.0,places=2)
        self.assertGreater(metrics['band_energy_percent']['mid_250_4000_hz'],99.0)
        self.assertEqual(metrics['samples_at_or_above_full_scale_percent'],0)
        opposed=listening.measure_mix(np.column_stack((tone,-tone)),np)
        self.assertAlmostEqual(opposed['left_right_correlation'],-1.0,places=2)

    def test_silence_and_overload_measurements(self):
        silence=listening.measure_mix(np.zeros((100,2)),np)
        self.assertIsNone(silence['sample_peak_dbfs'])
        self.assertIsNone(silence['left_right_correlation'])
        overloaded=listening.measure_mix(np.ones((100,2))*1.1,np)
        self.assertGreater(overloaded['sample_peak_dbfs'],0)
        self.assertEqual(overloaded['samples_at_or_above_full_scale_percent'],100)
