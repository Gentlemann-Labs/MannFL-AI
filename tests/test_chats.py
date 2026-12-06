import base64
import json
import os
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from mannfl_ai import chats, references, server


class ChatTests(unittest.TestCase):
    def test_separate_chats_persist_text_and_attachment_labels(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'LOCALAPPDATA': directory}):
            first = chats.create_chat('Song one')
            second = chats.create_chat('Song two')
            chats.add_exchange(first['id'], 'How is the mix?', 'Try lowering the bass.', ['Recorded output audio'])
            self.assertEqual(chats.get_chat(first['id'])['messages'][1]['content'], 'Try lowering the bass.')
            self.assertEqual(chats.get_chat(second['id'])['messages'], [])
            self.assertEqual(len(chats.list_chats()), 2)
            self.assertTrue((Path(directory) / 'MannFLAI' / 'chats.json').exists())

    def test_selected_mixer_tap_is_forwarded_to_gemini(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'LOCALAPPDATA': directory}):
            chat = chats.create_chat('Vocal')
            app = ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
            thread = threading.Thread(target=app.serve_forever, daemon=True)
            thread.start()
            url = 'http://127.0.0.1:%s/api/v1/chat/send' % app.server_address[1]
            request = Request(url, data=json.dumps({'chat_id':chat['id'], 'text':'How is the vocal?', 'include_audio':True, 'audio_source':'1234abcd', 'analysis_focus':'vocals'}).encode(), headers={'Content-Type':'application/json'})
            audio = {'mime_type':'audio/wav','data':'YXVkaW8='}
            try:
                with patch.object(server.track_receiver, 'audio', return_value=(audio, {'source':'FL mixer tap'})) as tap, patch.object(server.recorder, 'audio') as system, patch.object(server, 'generate_reply', return_value='Feedback') as provider:
                    with urlopen(request) as response:
                        data = json.load(response)
                    tap.assert_called_once_with('1234abcd')
                    system.assert_not_called()
                    self.assertEqual(provider.call_args.kwargs['audio'], audio)
                    self.assertEqual(provider.call_args.kwargs['measurements']['source'], 'FL mixer tap')
                    self.assertIn('Mixer tap audio (1234abcd)', data['chat']['messages'][0]['attachments'])
            finally:
                app.shutdown(); app.server_close(); thread.join()

    def test_chat_sends_selected_media_and_saves_only_text(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'LOCALAPPDATA': directory}):
            chat = chats.create_chat('Song')
            ref = references.save_reference('Project', {'channels': ['Kick']})
            app = ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
            thread = threading.Thread(target=app.serve_forever, daemon=True)
            thread.start()
            url = 'http://127.0.0.1:%s/api/v1/chat/send' % app.server_address[1]
            image = {'mime_type': 'image/jpeg', 'data': base64.b64encode(b'\xff\xd8\xffsample-image').decode()}
            audio = {'mime_type': 'audio/wav', 'data': 'c2FtcGxlLWF1ZGlv'}
            def post(payload):
                request = Request(url, data=json.dumps(payload).encode(), headers={'Content-Type':'application/json'})
                return urlopen(request)
            try:
                with patch.object(server.recorder, 'audio', return_value=(audio, {'duration_seconds': 3})), patch.object(server, 'generate_reply', return_value='Feedback') as provider:
                    with post({'chat_id': chat['id'], 'text':'Listen and look', 'reference_id':ref['id'], 'include_audio':True, 'image':image, 'analysis_focus':'vocals'}) as response:
                        self.assertEqual(json.load(response)['chat']['messages'][1]['content'], 'Feedback')
                    self.assertEqual(provider.call_args.kwargs['image'], image)
                    self.assertEqual(provider.call_args.kwargs['audio'], audio)
                    self.assertEqual(provider.call_args.kwargs['analysis_focus'], 'vocals')
                    self.assertEqual(provider.call_args.kwargs['reference']['id'], ref['id'])
                    saved = (Path(directory) / 'MannFLAI' / 'chats.json').read_text()
                    self.assertNotIn(image['data'], saved)
                    self.assertNotIn(audio['data'], saved)
                    self.assertIn('Pasted image', saved)
                with patch.object(server, 'generate_reply') as provider:
                    with self.assertRaises(HTTPError) as error:
                        post({'chat_id':chat['id'], 'text':'Look', 'image':{'mime_type':'image/jpeg','data':'bm90LWpwZWc='}})
                    self.assertEqual(error.exception.code, 400)
                    provider.assert_not_called()
            finally:
                app.shutdown()
                app.server_close()
                thread.join()

if __name__ == '__main__': unittest.main()
