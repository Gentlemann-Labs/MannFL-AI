import base64
import io
import unittest
from unittest.mock import patch

from PIL import Image
from mannfl_ai import screens


class ScreenTests(unittest.TestCase):
    def test_captured_window_is_scaled_to_jpeg(self):
        source = Image.new('RGB', (3000, 2000), 'red')
        with patch.object(screens, '_find_fl_window', return_value=123), patch('PIL.ImageGrab.grab', return_value=source) as grab:
            result = screens.capture_fl_window()
        grab.assert_called_once_with(window=123)
        self.assertEqual(result['mime_type'], 'image/jpeg')
        image = Image.open(io.BytesIO(base64.b64decode(result['data'])))
        self.assertEqual(image.format, 'JPEG')
        self.assertEqual(image.size, (1920, 1280))

    def test_missing_visible_window_is_reported(self):
        with patch.object(screens, '_find_fl_window', side_effect=RuntimeError('No FL window')):
            with self.assertRaisesRegex(RuntimeError, 'No FL window'):
                screens.capture_fl_window()

if __name__ == '__main__': unittest.main()
