import unittest
import numpy as np
from mannfl_ai.deep_analysis import analyze_samples, analyze_blocks

class DeepAnalysisTests(unittest.TestCase):
    def test_known_signal_and_stereo(self):
        rate=44100
        time=np.arange(rate*2)/rate
        signal=0.5*np.sin(2*np.pi*1000*time)
        data=np.column_stack((signal,signal))
        m=analyze_samples(data,rate,mode='vocals')
        self.assertEqual(m['duration_seconds'],2)
        self.assertAlmostEqual(m['sample_peak_dbfs'],-6.02,places=1)
        self.assertAlmostEqual(m['rms_dbfs'],-9.03,places=1)
        self.assertAlmostEqual(m['left_right_correlation'],1,places=3)
        self.assertGreater(m['band_energy_percent']['mid_250_4000_hz'],99)
        self.assertAlmostEqual(m['spectral_centroid_hz'],1000,delta=5)
        self.assertIn('does not isolate',m['limitations'])

    def test_noisy_block_sizes_silence_and_cancellation(self):
        samples=np.zeros((44100,2))
        m=analyze_blocks((samples[i:i+1000] for i in range(0,len(samples),1000)),44100,2)
        self.assertIsNone(m['rms_dbfs'])
        self.assertIsNone(m['spectral_centroid_hz'])
        with self.assertRaises(InterruptedError):
            analyze_blocks([samples],44100,2,cancelled=lambda:True)
        with self.assertRaises(ValueError):
            analyze_samples(np.ones((10,3)),44100)

    def test_block_boundaries_do_not_lose_frequency_data(self):
        t=np.arange(44100)/44100
        samples=np.sin(2*np.pi*1000*t)[:,None]
        m=analyze_blocks((samples[i:i+2000] for i in range(0,len(samples),2000)),44100,1)
        self.assertGreater(m['band_energy_percent']['mid_250_4000_hz'],99)
        self.assertIsNone(m['left_right_correlation'])

if __name__=='__main__': unittest.main()
