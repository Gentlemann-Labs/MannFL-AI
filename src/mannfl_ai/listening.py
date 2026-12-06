"""Bounded in-memory Windows output recorder, gated by FL playback."""
import base64
from collections import deque
import io
import threading
import wave

from .harmony import analyze_harmony
from .deep_analysis import analyze_samples

RATE = 44100
MAX_SECONDS = 30


def measure_mix(samples, np):
    """Measure the recorded stereo output; never infer individual source levels."""
    if samples.ndim != 2 or samples.shape[1] != 2 or not len(samples) or not np.isfinite(samples).all():
        raise ValueError("Invalid stereo audio")
    data = samples.astype(np.float64, copy=False)
    def db(value):
        return round(float(20 * np.log10(value)), 1) if value > 0 else None
    left, right = data[:, 0], data[:, 1]
    rms = lambda x: float(np.sqrt(np.mean(x * x)))
    peak = float(np.max(np.abs(data)))
    ac_l, ac_r = left - np.mean(left), right - np.mean(right)
    denominator = float(np.sqrt(np.sum(ac_l * ac_l) * np.sum(ac_r * ac_r)))
    correlation = round(float(np.clip(np.sum(ac_l * ac_r) / denominator, -1, 1)), 3) if denominator > 1e-12 else None
    # Average Hann-windowed spectra in non-overlapping blocks. Ratios are
    # relative to 20 Hz–20 kHz and are not a frequency-response measurement.
    length = 8192
    window = np.hanning(length)
    frequencies = np.fft.rfftfreq(length, 1 / RATE)
    bands = [(20, 250), (250, 4000), (4000, 20000)]
    powers = np.zeros(3, dtype=np.float64)
    for offset in range(0, len(data), length):
        block = data[offset:offset + length]
        if len(block) < 2:
            continue
        framed = np.zeros((length, 2), dtype=np.float64)
        framed[:len(block)] = block
        spectrum = np.abs(np.fft.rfft(framed * window[:, None], axis=0)) ** 2
        for i, (low, high) in enumerate(bands):
            powers[i] += np.sum(spectrum[(frequencies >= low) & (frequencies < high)])
    total = float(np.sum(powers))
    ratios = [round(float(x / total * 100), 1) for x in powers] if total > 1e-20 else [None] * 3
    return {"source": "Selected Windows stereo output; may include other applications",
            "duration_seconds": round(len(data) / RATE, 2), "sample_rate_hz": RATE,
            "sample_peak_dbfs": db(peak), "stereo_rms_dbfs": db(rms(data)),
            "left_rms_dbfs": db(rms(left)), "right_rms_dbfs": db(rms(right)),
            "samples_at_or_above_full_scale_percent": round(float(np.mean(np.abs(data) >= 1.0) * 100), 4),
            "left_right_correlation": correlation,
            "band_energy_percent": {"low_20_250_hz": ratios[0], "mid_250_4000_hz": ratios[1], "high_4000_20000_hz": ratios[2]},
            "limitations": "Whole output mix only; sample peak not true peak; unweighted RMS is not LUFS; band energy is relative, not a diagnosis or individual-track level."}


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

    def _samples(self):
        _, np = _backend()
        with self.lock:
            chunks = list(self.chunks)
        if not chunks:
            raise ValueError("No audio captured yet. Arm the recorder and play FL Studio.")
        samples = np.concatenate(chunks, axis=0)
        return samples, np

    def measure(self):
        samples, np = self._samples()
        return measure_mix(samples, np)

    def audio(self):
        samples, np = self._samples()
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
        measurements = measure_mix(samples, np)
        measurements['harmony_estimates'] = analyze_harmony(samples, RATE, np)
        measurements['signal_details'] = analyze_samples(samples, RATE)
        return {"mime_type":"audio/wav", "data":base64.b64encode(buff.getvalue()).decode('ascii')}, measurements
