"""Bounded in-memory Windows output recorder, gated by FL playback."""
import base64
from collections import deque
import io
import threading
import wave

RATE = 44100
MAX_SECONDS = 30


def _backend():
    try:
        import soundcard
        import numpy
        return soundcard, numpy
    except (ImportError, OSError) as exc:
        raise RuntimeError("Listening dependencies unavailable: %s" % exc) from exc


def list_outputs():
    soundcard, _ = _backend()
    devices = soundcard.all_microphones(include_loopback=True)
    return [{"id": d.id, "name": d.name} for d in devices if d.isloopback]


class OutputRecorder:
    def __init__(self, playback_status):
        self.playback_status = playback_status
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.thread = None
        self.chunks = deque(maxlen=MAX_SECONDS)
        self.detail = "Recorder off"
        self.device_id = None
        self.recording = False

    def start(self, device_id):
        if not isinstance(device_id, str) or not device_id or len(device_id) > 512:
            raise ValueError("Select a Windows output device")
        with self.lock:
            if self.thread and self.thread.is_alive():
                raise RuntimeError("Recorder is already running")
            self.device_id = device_id
            self.chunks.clear()
            self.stop_event.clear()
            self.detail = "Starting recorder"
            self.thread = threading.Thread(target=self._run, daemon=True, name="MannFL-OutputRecorder")
            self.thread.start()

    def stop(self):
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=2)
        with self.lock:
            self.recording = False
            self.detail = "Recorder stopped; captured audio remains available until cleared"

    def clear(self):
        with self.lock:
            self.chunks.clear()

    def status(self):
        with self.lock:
            return {"armed": bool(self.thread and self.thread.is_alive() and not self.stop_event.is_set()),
                    "recording": self.recording,
                    "seconds_buffered": round(sum(len(x) for x in self.chunks) / RATE, 1),
                    "detail": self.detail}

    def _run(self):
        try:
            soundcard, np = _backend()
            outputs = [d for d in soundcard.all_microphones(include_loopback=True)
                       if d.isloopback and d.id == self.device_id]
            if len(outputs) != 1:
                raise RuntimeError("Selected output is unavailable; refresh the device list")
            with outputs[0].recorder(samplerate=RATE, channels=2) as source:
                while not self.stop_event.is_set():
                    status = self.playback_status()
                    if not status.get("connected") or not (status.get("data") or {}).get("playing"):
                        with self.lock:
                            self.recording = False
                            self.detail = "Armed; waiting for FL Studio playback"
                        self.stop_event.wait(0.25)
                        continue
                    samples = np.asarray(source.record(numframes=RATE), dtype=np.float32)
                    if samples.ndim != 2 or samples.shape[1] != 2 or not np.isfinite(samples).all():
                        raise RuntimeError("The selected output returned invalid stereo audio")
                    if self.stop_event.is_set():
                        break
                    with self.lock:
                        self.recording = True
                        self.detail = "Recording Windows output while FL Studio is playing"
                        self.chunks.append(samples.copy())
        except Exception as exc:
            with self.lock:
                self.recording = False
                self.detail = "Recorder error: %s" % exc

    def audio(self):
        _, np = _backend()
        with self.lock:
            chunks = list(self.chunks)
        if not chunks:
            raise ValueError("No audio captured yet. Arm the recorder and play FL Studio.")
        samples = np.concatenate(chunks, axis=0)
        peak = float(np.max(np.abs(samples)))
        if peak < 0.00001:
            raise ValueError("Captured output is silent. Check the selected Windows output.")
        pcm = (np.clip(samples, -1, 1) * 32767).astype('<i2').tobytes()
        buff = io.BytesIO()
        with wave.open(buff, 'wb') as wav:
            wav.setnchannels(2)
            wav.setsampwidth(2)
            wav.setframerate(RATE)
            wav.writeframes(pcm)
        return {"mime_type":"audio/wav", "data":base64.b64encode(buff.getvalue()).decode('ascii')}, {"peak":round(peak,5), "seconds":round(len(samples)/RATE,2)}
