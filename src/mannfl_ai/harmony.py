"""Rough tonal hints from a bounded mix; not note transcription."""

NOTES = ('C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B')


def analyze_harmony(samples, rate, np):
    """Summarize pitch-class energy and rough triad candidates per two seconds.

    Simple spectral templates are intentionally labelled tentative, not a
    replacement for Essentia/Basic Pitch or validated chord recognition.
    """
    if samples.ndim != 2 or samples.shape[1] != 2 or not len(samples) or not np.isfinite(samples).all():
        raise ValueError('Expected finite stereo audio')
    if not isinstance(rate, (int, float)) or not np.isfinite(rate) or rate < 8000 or rate > 192000:
        raise ValueError('Unsupported sample rate')
    rate = int(rate)
    result = {'engine': 'MannFL experimental spectral templates (NumPy)',
              'scope': 'captured stereo signal; refer to audio source for routing', 'key': None, 'chord_candidates': [],
              'limitations': 'Tentative major/minor triad candidates only; harmonics, drums, tuning and dense mixes can mislead; stereo cancellation triggers single-channel analysis. Not note transcription, a verified key, or per-track analysis.'}
    result['skipped_windows'] = []
    step = 2 * rate
    templates = []
    for root in range(12):
        for quality, intervals in [('major', (0, 4, 7)), ('minor', (0, 3, 7))]:
            template = np.zeros(12)
            for interval in intervals:
                template[(root + interval) % 12] = 1
            templates.append((root, quality, template / np.linalg.norm(template)))
    for start in range(0, len(samples), step):
        chunk = samples[start:start + step]
        if len(chunk) < rate // 2:
            continue
        stereo = chunk.astype(np.float64, copy=False)
        mono = stereo.mean(axis=1)
        channel_rms = np.sqrt(np.mean(stereo * stereo, axis=0))
        mono_rms = np.sqrt(np.mean(mono * mono))
        # A phase-inverted stereo signal may cancel during mono downmix; use
        # the stronger channel and report that the analysis is incomplete.
        downmix = 'stereo mean'
        if np.max(channel_rms) >= 1e-4 and mono_rms < 0.1 * np.max(channel_rms):
            mono = stereo[:, int(np.argmax(channel_rms))].copy()
            mono_rms = np.sqrt(np.mean(mono * mono))
            downmix = 'single channel due to phase cancellation'
        if mono_rms < 1e-4:
            result['skipped_windows'].append({'start_seconds': round(start/rate, 2), 'reason': 'silence or very low level'})
            continue
        mono -= np.mean(mono)
        frequencies = np.fft.rfftfreq(len(mono), 1 / rate)
        spectrum = np.abs(np.fft.rfft(mono * np.hanning(len(mono))))
        valid = (frequencies >= 65) & (frequencies <= 2100)
        f, amplitudes = frequencies[valid], spectrum[valid]
        if not len(f) or float(amplitudes.max()) <= 0:
            continue
        # Retain local spectral peaks only; broad spectral noise is uninformative.
        peaks = np.zeros(len(f), dtype=bool)
        if len(f) > 2:
            peaks[1:-1] = (amplitudes[1:-1] > amplitudes[:-2]) & (amplitudes[1:-1] >= amplitudes[2:])
        peaks &= amplitudes >= amplitudes.max() * 0.04
        # Noisy/percussive segments can produce many accidental pitch bins.
        # Require a minimum concentration of spectral energy in the strongest
        # peaks; this is a conservative heuristic, not a confidence score.
        total_energy = float(np.sum(amplitudes * amplitudes))
        f, amplitudes = f[peaks], amplitudes[peaks]
        if not len(f) or total_energy <= 1e-20:
            continue
        peak_power = amplitudes * amplitudes
        top = np.partition(peak_power, -min(12, len(peak_power)))[-min(12, len(peak_power)):]
        if float(np.sum(top)) / total_energy < 0.12:
            result['skipped_windows'].append({'start_seconds': round(start/rate, 2), 'reason': 'weak tonal evidence'})
            continue
        classes = np.rint(69 + 12 * np.log2(f / 440)).astype(int) % 12
        chroma = np.bincount(classes, weights=amplitudes, minlength=12)
        # A single note or an incomplete interval cannot determine a triad.
        # Refrain from filling gaps with guessed notes.
        if np.count_nonzero(chroma >= 0.12 * np.max(chroma)) < 3:
            result['skipped_windows'].append({'start_seconds': round(start/rate, 2), 'reason': 'fewer than three distinct pitch classes'})
            continue
        norm = np.linalg.norm(chroma)
        if norm <= 1e-12:
            continue
        chroma /= norm
        ranked = sorted(((float(np.dot(chroma, t)), root, quality) for root, quality, t in templates), reverse=True)
        candidates = [{'chord': NOTES[root] + ('m' if quality == 'minor' else ''), 'similarity': round(score, 3)} for score, root, quality in ranked[:3]]
        result['chord_candidates'].append({'start_seconds': round(start / rate, 2), 'end_seconds': round((start + len(chunk)) / rate, 2), 'candidates': candidates, 'audio_downmix': downmix})
    # Optional Essentia key estimator; absence or binary incompatibility must
    # never prevent normal chat. Chord candidates remain our own templates.
    try:
        from essentia.standard import KeyExtractor
        mono = samples.mean(axis=1).astype(np.float32)
        if result['chord_candidates'] and float(np.sqrt(np.mean(mono * mono))) >= 1e-4:
            key, scale, strength = KeyExtractor(sampleRate=rate)(mono)
            if np.isfinite(strength):
                result['key'] = {'candidate': str(key) + ' ' + str(scale),
                                 'strength': round(float(strength), 3),
                                 'engine': 'Essentia KeyExtractor',
                                 'note': 'A relative algorithm score, not a calibrated probability.'}
        result['essentia_status'] = 'available'
    except (ImportError, OSError):
        result['essentia_status'] = 'unavailable in this Python environment'
    except Exception as exc:
        result['essentia_status'] = 'analysis failed: ' + type(exc).__name__
    if not result['chord_candidates']:
        result['detail'] = 'No usable tonal candidate; try a clear sustained harmonic section.'
    return result
