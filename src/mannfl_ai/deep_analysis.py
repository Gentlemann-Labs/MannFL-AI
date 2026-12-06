"""Streaming, local measurements of in-memory PCM audio.

These are measurements of the supplied signal, not source separation,
mastering certification, or subjective sound-quality judgments.
"""
import numpy as np

CHUNK_FRAMES = 65536
MODES = ('production', 'mix', 'master', 'vocals')


def analyze_blocks(blocks, rate, channels, mode='mix', source='Audio buffer', total_frames=None, progress=None, cancelled=None, bit_depth=None):
    """Analyze an iterable of in-memory float PCM arrays without writing files."""
    if mode not in MODES:
        raise ValueError('Choose production, mix, master, or vocals.')
    if channels not in (1, 2) or not 8000 <= rate <= 192000 or (bit_depth is not None and bit_depth not in (8, 16, 24, 32)):
        raise ValueError('Unsupported channels or sample rate.')
    frame_count = 0
    sums = np.zeros(channels, dtype=np.float64)
    squares = np.zeros(channels, dtype=np.float64)
    cross = 0.0
    peak = 0.0
    clipped = 0
    band_power = np.zeros(3)
    spectral_power = 0.0
    spectral_weight = 0.0
    fft_size = 8192
    freq = np.fft.rfftfreq(fft_size, 1.0 / rate)
    mask = (freq >= 20) & (freq < min(20000, rate / 2))
    bands = ((20, 250), (250, 4000), (4000, 20000))
    window = np.hanning(fft_size)
    pending = np.empty((0, channels), dtype=np.float64)
    for data in blocks:
        if cancelled and cancelled():
            raise InterruptedError('Analysis cancelled.')
        data = np.asarray(data, dtype=np.float64)
        if data.ndim != 2 or data.shape[1] != channels or not np.isfinite(data).all():
            raise ValueError('Invalid PCM audio block.')
        if not len(data):
            continue
        frame_count += len(data)
        sums += np.sum(data, axis=0)
        squares += np.sum(data * data, axis=0)
        if channels == 2:
            cross += float(np.sum(data[:, 0] * data[:, 1]))
        peak = max(peak, float(np.max(np.abs(data))))
        # Include the largest representable positive PCM sample.
        clipped += int(np.count_nonzero(np.abs(data) >= 1.0 - (1.0 / (2 ** (bit_depth - 1)) if bit_depth else 0)))
        framed = np.concatenate((pending, data), axis=0) if len(pending) else data
        complete = (len(framed) // fft_size) * fft_size
        pending = framed[complete:].copy()
        for offset in range(0, complete, fft_size):
            part = framed[offset:offset + fft_size]
            powers = np.mean(np.abs(np.fft.rfft(part * window[:, None], axis=0)) ** 2, axis=1)
            for i, (low, high) in enumerate(bands):
                band_power[i] += np.sum(powers[(freq >= low) & (freq < high)])
            spectral_power += float(np.sum(powers[mask]))
            spectral_weight += float(np.sum(freq[mask] * powers[mask]))
        if progress and total_frames:
            progress(min(1.0, frame_count / total_frames))
    if not frame_count:
        raise ValueError('No audio was available to analyze.')
    rms = np.sqrt(np.sum(squares) / (frame_count * channels))
    def db(value):
        return round(float(20 * np.log10(value)), 2) if value > 0 else None
    correlation = None
    if channels == 2:
        left_var = float(squares[0] - sums[0] ** 2 / frame_count)
        right_var = float(squares[1] - sums[1] ** 2 / frame_count)
        den = np.sqrt(max(left_var, 0) * max(right_var, 0))
        if den > 1e-12:
            correlation = round(float(np.clip((cross - sums[0]*sums[1]/frame_count) / den, -1, 1)), 4)
    power_total = float(sum(band_power))
    band_names = ('low_20_250_hz', 'mid_250_4000_hz', 'high_4000_20000_hz')
    ratios = {name: round(float(value / power_total * 100), 1) if power_total > 1e-20 else None for name, value in zip(band_names, band_power)}
    return {'source': source, 'mode': mode, 'duration_seconds': round(frame_count / rate, 3),
            'sample_rate_hz': rate, 'channels': channels, 'bit_depth': bit_depth,
            'sample_peak_dbfs': db(peak), 'rms_dbfs': db(rms),
            'channel_rms_dbfs': [db(np.sqrt(value / frame_count)) for value in squares],
            'crest_factor_db': round(float(20 * np.log10(peak / rms)), 2) if rms > 0 else None,
            'full_scale_samples_percent': round(100 * clipped / (frame_count * channels), 5),
            'left_right_correlation': correlation,
            'spectral_centroid_hz': round(spectral_weight / spectral_power, 1) if spectral_power > 1e-20 else None,
            'band_energy_percent': ratios,
            'limitations': 'Whole supplied signal, not individual instruments. RMS is unweighted and not LUFS; sample peak is not true peak; full-scale samples do not prove clipping. Band ratios and correlation do not diagnose mix quality. Vocal mode does not isolate a vocal or assess pitch, diction, emotion, or room noise.'}



def analyze_samples(samples, rate, mode='mix'):
    """Analyze a mono or stereo in-memory sample array without writing files."""
    data = np.asarray(samples)
    if data.ndim == 1:
        data = data[:, None]
    if data.ndim != 2:
        raise ValueError('Expected mono or stereo audio.')
    return analyze_blocks((data[i:i + CHUNK_FRAMES] for i in range(0, len(data), CHUNK_FRAMES)), rate, data.shape[1], mode=mode, total_frames=len(data))
