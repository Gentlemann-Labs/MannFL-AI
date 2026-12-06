import base64
import io
import socket
import time
import unittest
import wave

import numpy as np
from mannfl_ai.track_audio import HEADER, FRAMES, TrackAudioReceiver


def packet(instance=25, seq=0, rate=44100, amplitude=0.25, drops=0):
    samples = np.full((FRAMES, 2), amplitude, dtype='<f4')
    return HEADER.pack(b'MFAT', 1, 2, FRAMES, rate, instance, seq, drops) + samples.tobytes()


class TrackAudioTests(unittest.TestCase):
    def test_accept_audio_export_native_rate_and_gap_reporting(self):
        receiver = TrackAudioReceiver()
        self.assertTrue(receiver.accept_packet(packet(seq=2, rate=48000)))
        self.assertTrue(receiver.accept_packet(packet(seq=5, rate=48000, drops=256)))
        self.assertFalse(receiver.accept_packet(packet(seq=5, rate=48000)))
        info = receiver.list_sources()[0]
        self.assertEqual(info['id'], '00000019')
        self.assertEqual(info['lost_packets'], 2)
        self.assertEqual(info['sender_dropped_frames'], 256)
        audio, metrics = receiver.audio(info['id'])
        with wave.open(io.BytesIO(base64.b64decode(audio['data'])), 'rb') as wav:
            self.assertEqual(wav.getframerate(), 48000)
            self.assertEqual(wav.getnframes(), FRAMES * 2)
        self.assertAlmostEqual(metrics['sample_peak_dbfs'], -12.04, places=1)
        self.assertEqual(metrics['lost_packets'], 2)
        self.assertEqual(metrics['sample_rate_hz'], 48000)

    def test_reject_invalid_and_nonfinite_input(self):
        receiver = TrackAudioReceiver()
        self.assertFalse(receiver.accept_packet(b'invalid'))
        self.assertFalse(receiver.accept_packet(packet(rate=0)))
        self.assertFalse(receiver.accept_packet(packet(amplitude=float('nan'))))
        self.assertEqual(receiver.list_sources(), [])
        with self.assertRaises(ValueError): receiver.audio('00000019')

    def test_oldest_audio_removed_on_limit_and_streams_pruned(self):
        receiver = TrackAudioReceiver()
        for seq in range(940):
            self.assertTrue(receiver.accept_packet(packet(seq=seq, rate=8000)))
        info=receiver.list_sources()[0]
        self.assertEqual(info['seconds_buffered'], 30)
        receiver.sources[info['id']]['last_seen'] -= 61
        self.assertEqual(receiver.list_sources(), [])

    def test_loopback_server_lifecycle(self):
        receiver = TrackAudioReceiver(port=0)
        self.assertTrue(receiver.start())
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.sendto(packet(), ('127.0.0.1', receiver.port))
            end = time.monotonic() + 2
            while not receiver.list_sources() and time.monotonic() < end:
                time.sleep(.01)
            self.assertEqual(receiver.list_sources()[0]['id'], '00000019')
        finally:
            sock.close()
            receiver.stop()
        self.assertEqual(receiver.list_sources(), [])

if __name__ == '__main__': unittest.main()
