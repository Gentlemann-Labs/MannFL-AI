"""Receive opt-in FL mixer-plugin audio over loopback, keeping a bounded buffer.

The UDP data is local and unauthenticated: another local process could imitate
an instance. This receiver never sends audio to any external service.
"""
import base64
from collections import deque
import io
import socket
import struct
import threading
import time
import wave

import numpy as np
from .deep_analysis import analyze_samples
from .harmony import analyze_harmony

HEADER = struct.Struct('<4sBBHIIII')
MAGIC = b'MFAT'
VERSION = 1
FRAMES = 256
CHANNELS = 2
MAX_STREAMS = 4
MAX_SECONDS = 30
MAX_WAV_BYTES = 10 * 1024 * 1024
STALE_SECONDS = 60


class TrackAudioReceiver:
    def __init__(self, port=8766):
        self.port = port
        self.lock = threading.RLock()
        self.sources = {}
        self.socket = None
        self.thread = None
        self.stop_event = threading.Event()
        self.error = None

    def start(self):
        with self.lock:
            if self.thread and self.thread.is_alive():
                return True
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                sock.bind(('127.0.0.1', self.port))
                sock.settimeout(0.25)
            except OSError as exc:
                sock.close()
                self.error = 'Mixer receiver unavailable: %s' % exc
                return False
            self.port = sock.getsockname()[1]
            self.socket = sock
            self.error = None
            self.stop_event.clear()
            self.thread = threading.Thread(target=self._run, daemon=True, name='MannFL-TrackAudio')
            self.thread.start()
            return True

    def stop(self):
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=1)
        with self.lock:
            if self.socket:
                self.socket.close()
                self.socket = None
            self.sources.clear()

    def _run(self):
        while not self.stop_event.is_set():
            try:
                data, address = self.socket.recvfrom(4096)
                if address[0] == '127.0.0.1':
                    self.accept_packet(data)
            except socket.timeout:
                continue
            except OSError:
                break

    def _expire(self, now):
        for sid in list(self.sources):
            if now - self.sources[sid]['last_seen'] > STALE_SECONDS:
                del self.sources[sid]

    def accept_packet(self, raw):
        if len(raw) != HEADER.size + FRAMES * CHANNELS * 4:
            return False
        magic, version, channels, frames, rate, numeric_id, seq, sender_drops = HEADER.unpack_from(raw)
        if (magic != MAGIC or version != VERSION or channels != CHANNELS or frames != FRAMES
                or not 8000 <= rate <= 192000):
            return False
        data = np.frombuffer(raw, dtype='<f4', offset=HEADER.size).reshape(FRAMES, CHANNELS)
        if not np.isfinite(data).all() or np.max(np.abs(data)) > 64:
            return False
        now = time.monotonic()
        sid = format(numeric_id, '08x')
        with self.lock:
            self._expire(now)
            state = self.sources.get(sid)
            if state is None:
                if len(self.sources) >= MAX_STREAMS:
                    return False
                state = {'rate': rate, 'blocks': deque(), 'frames': 0, 'last_seq': None,
                         'lost_packets': 0, 'sender_drops': 0, 'last_seen': now}
                self.sources[sid] = state
            if state['rate'] != rate:
                state.update(rate=rate, blocks=deque(), frames=0, last_seq=None,
                             lost_packets=0, sender_drops=0)
            if state['last_seq'] is not None:
                distance = (seq - state['last_seq']) & 0xffffffff
                if distance == 0 or distance >= 0x80000000:
                    return False
                state['lost_packets'] += distance - 1
            state['last_seq'] = seq
            state['sender_drops'] = sender_drops
            state['last_seen'] = now
            state['blocks'].append(data.copy())
            state['frames'] += FRAMES
            max_frames = min(MAX_SECONDS * rate, MAX_WAV_BYTES // (CHANNELS * 2))
            while state['frames'] > max_frames and state['blocks']:
                excess = state['frames'] - max_frames
                oldest = state['blocks'].popleft()
                if excess < len(oldest):
                    state['blocks'].appendleft(oldest[excess:].copy())
                    state['frames'] -= excess
                else:
                    state['frames'] -= len(oldest)
            return True

    def list_sources(self):
        now = time.monotonic()
        with self.lock:
            self._expire(now)
            return [{'id': sid, 'sample_rate_hz': s['rate'],
                     'seconds_buffered': round(s['frames'] / s['rate'], 2),
                     'seconds_since_last_packet': round(now - s['last_seen'], 1),
                     'lost_packets': s['lost_packets'], 'sender_dropped_frames': s['sender_drops']}
                    for sid, s in self.sources.items()]

    def audio(self, source_id):
        if not isinstance(source_id, str) or len(source_id) != 8:
            raise ValueError('Invalid mixer source')
        with self.lock:
            self._expire(time.monotonic())
            state = self.sources.get(source_id)
            if state is None or not state['blocks']:
                raise ValueError('Mixer source unavailable; enable its audio tap and play audio')
            blocks = list(state['blocks'])
            rate = state['rate']
            lost, dropped = state['lost_packets'], state['sender_drops']
        samples = np.concatenate(blocks, axis=0)
        if np.max(np.abs(samples)) < 1e-5:
            raise ValueError('Mixer source contains only silence; play or record audio into this track')
        pcm = (np.clip(samples, -1, 1) * 32767).astype('<i2').tobytes()
        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as wav:
            wav.setnchannels(CHANNELS)
            wav.setsampwidth(2)
            wav.setframerate(rate)
            wav.writeframes(pcm)
        details = analyze_samples(samples, rate)
        duration = round(len(samples) / rate, 2)
        measurements = {'source': 'FL Studio mixer plugin input; source identified by plugin instance, not track name',
                        'duration_seconds': duration, 'sample_rate_hz': rate,
                        'sample_peak_dbfs': details['sample_peak_dbfs'], 'stereo_rms_dbfs': details['rms_dbfs'],
                        'left_rms_dbfs': details['channel_rms_dbfs'][0], 'right_rms_dbfs': details['channel_rms_dbfs'][1],
                        'samples_at_or_above_full_scale_percent': details['full_scale_samples_percent'],
                        'left_right_correlation': details['left_right_correlation'], 'signal_details': details,
                        'harmony_estimates': analyze_harmony(samples, rate, np),
                        'lost_packets': lost, 'sender_dropped_frames': dropped,
                        'limitations': 'Bounded live plugin input, no offline rendering. Dropped UDP packets can make the audio discontinuous. The plugin input is affected by mixer routing and slot position. PCM sent to Gemini is clipped to [-1,1].'}
        return {'mime_type': 'audio/wav', 'data': base64.b64encode(buffer.getvalue()).decode('ascii')}, measurements
