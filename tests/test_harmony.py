import sys
import types
import unittest
from unittest.mock import patch
import numpy as np
from mannfl_ai.harmony import analyze_harmony

RATE = 44100

def chord(frequencies, seconds=2):
    t = np.arange(int(RATE * seconds)) / RATE
    audio = sum(np.sin(2*np.pi*f*t) for f in frequencies) / len(frequencies)
    return np.column_stack((audio, audio))

class HarmonyTests(unittest.TestCase):
    def test_major_and_minor_are_detected_as_candidates(self):
        audio = np.concatenate([chord([261.626, 329.628, 391.995]), chord([220, 261.626, 329.628])])
        result = analyze_harmony(audio, RATE, np)
        self.assertEqual([frame['candidates'][0]['chord'] for frame in result['chord_candidates']], ['C', 'Am'])
        self.assertEqual(result['chord_candidates'][1]['start_seconds'], 2)
        self.assertIsNone(result['key'])

    def test_silence_has_no_fabricated_chord(self):
        result = analyze_harmony(np.zeros((RATE, 2)), RATE, np)
        self.assertEqual(result['chord_candidates'], [])
        self.assertIsNone(result['key'])
        self.assertIn('No usable', result['detail'])

    def test_noise_and_single_note_do_not_become_invented_chords(self):
        rng = np.random.default_rng(14)
        signals = [rng.normal(0, 0.2, (RATE * 2, 2)), chord([440.0])]
        for signal in signals:
            result = analyze_harmony(signal, RATE, np)
            self.assertEqual(result['chord_candidates'], [])
            self.assertTrue(result['skipped_windows'])

    def test_harmonics_and_stereo_cancellation(self):
        rng = np.random.default_rng(88)
        clean = chord([195.997, 246.942, 293.665])
        clean += .1 * chord([391.994, 493.884, 587.33])
        clean += rng.normal(0, .01, clean.shape)
        result = analyze_harmony(clean, RATE, np)
        self.assertEqual(result['chord_candidates'][0]['candidates'][0]['chord'], 'G')
        inverted = np.column_stack((clean[:, 0], -clean[:, 0]))
        result = analyze_harmony(inverted, RATE, np)
        self.assertEqual(result['chord_candidates'][0]['candidates'][0]['chord'], 'G')
        self.assertIn('single channel', result['chord_candidates'][0]['audio_downmix'])

    def test_invalid_audio_is_rejected(self):
        signal = np.zeros((RATE, 2))
        signal[0, 0] = np.nan
        with self.assertRaises(ValueError):
            analyze_harmony(signal, RATE, np)
        with self.assertRaises(ValueError):
            analyze_harmony(np.zeros((RATE, 2)), 0, np)

    def test_optional_essentia_key_and_fallback_failure(self):
        standard = types.ModuleType('essentia.standard')
        standard.KeyExtractor = lambda **kwargs: lambda samples: ('C', 'major', 0.72)
        package = types.ModuleType('essentia')
        package.standard = standard
        with patch.dict(sys.modules, {'essentia': package, 'essentia.standard': standard}):
            result = analyze_harmony(chord([261.626,329.628,391.995]), RATE, np)
            self.assertEqual(result['key']['candidate'], 'C major')
            self.assertEqual(result['key']['engine'], 'Essentia KeyExtractor')
        standard.KeyExtractor = lambda **kwargs: (_ for _ in ()).throw(RuntimeError('failed'))
        with patch.dict(sys.modules, {'essentia': package, 'essentia.standard': standard}):
            result = analyze_harmony(chord([261.626,329.628,391.995]), RATE, np)
            self.assertIsNone(result['key'])
            self.assertEqual(result['essentia_status'], 'analysis failed: RuntimeError')
            self.assertEqual(result['chord_candidates'][0]['candidates'][0]['chord'], 'C')

if __name__ == '__main__': unittest.main()
