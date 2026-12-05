import base64
import json
import tempfile
import threading
import types
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from mannfl_ai import references, server, ai


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict('os.environ', {'LOCALAPPDATA': self.tmp.name})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_save_and_reload_reference(self):
        ref = references.save_reference(' Vocal ', {'tempo': 128, 'channels': []})
        self.assertEqual(ref['name'], 'Vocal')
        self.assertEqual(references.get_reference(ref['id'])['snapshot']['tempo'], 128)
        self.assertEqual(len(references.list_references()), 1)

    def test_gemini_receives_only_selected_reference_and_audio(self):
        captured = {}
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return b'{"candidates":[{"content":{"parts":[{"text":"Feedback"}]}}]}'
        def open_mock(req, timeout):
            captured['request'] = json.loads(req.data)
            return Response()
        with patch.dict('os.environ', {'GEMINI_API_KEY': 'test-key'}), patch('mannfl_ai.ai.urlopen', side_effect=open_mock):
            result = ai.generate_reply([{'role':'user','content':'What do you hear?'}],
                reference={'name':'Demo'}, audio={'mime_type':'audio/wav','data':'YWJj'})
        self.assertEqual(result, 'Feedback')
        parts = captured['request']['contents'][-1]['parts']
        self.assertIn('Demo', parts[1]['text'])
        self.assertEqual(parts[2]['inline_data']['data'], 'YWJj')

    def test_endpoints_validate_audio_and_save_server_snapshot(self):
        app = ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        thread = threading.Thread(target=app.serve_forever, daemon=True)
        thread.start()
        root = 'http://127.0.0.1:%d' % app.server_address[1]
        def post(path, body):
            req = Request(root + path, data=json.dumps(body).encode(), headers={'Content-Type':'application/json'})
            with urlopen(req) as r: return json.load(r)
        try:
            with patch.object(server.bridge, 'capture_snapshot', return_value={'tempo':120,'channels':[],'patterns':[]}):
                saved = post('/api/v1/references', {'name':'Studio', 'snapshot':{'tempo':999}})['reference']
            self.assertEqual(saved['snapshot']['tempo'], 120)
            with patch.object(server, 'generate_reply', return_value='Heard it') as call:
                result = post('/api/v1/analyze', {'text':'Listen','reference_id':saved['id'], 'audio':{'mime_type':'audio/wav','data':base64.b64encode(b'audio').decode()}})
                self.assertEqual(result['reply'], 'Heard it')
                self.assertEqual(call.call_args.kwargs['reference']['name'], 'Studio')
            with self.assertRaises(HTTPError) as error:
                post('/api/v1/analyze', {'text':'Listen','audio':{'mime_type':'text/html','data':'YWJj'}})
            self.assertEqual(error.exception.code, 400)
        finally:
            app.shutdown()
            app.server_close()
            thread.join()
