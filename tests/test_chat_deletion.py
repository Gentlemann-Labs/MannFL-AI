import json
import os
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from mannfl_ai import chats, server

class DeleteChatTests(unittest.TestCase):
    def test_delete_persists_and_preserves_other_chats(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'LOCALAPPDATA':directory}):
            first=chats.create_chat('First song'); second=chats.create_chat('Second song')
            chats.add_exchange(first['id'], 'Question', 'Answer', [])
            self.assertTrue(chats.delete_chat(first['id']))
            self.assertIsNone(chats.get_chat(first['id']))
            self.assertEqual(chats.get_chat(second['id'])['title'],'Second song')
            self.assertFalse(chats.delete_chat(first['id']))
            with self.assertRaises(ValueError): chats.delete_chat('../bad')
    def test_http_delete_rejects_foreign_origin_and_invalid_id(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'LOCALAPPDATA':directory}):
            chat=chats.create_chat('Song')
            app=ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
            thread=threading.Thread(target=app.serve_forever,daemon=True);thread.start()
            url='http://127.0.0.1:%d/api/v1/chat/delete'%app.server_address[1]
            def post(chat_id,origin=None):
                headers={'Content-Type':'application/json'}
                if origin:headers['Origin']=origin
                return urlopen(Request(url,data=json.dumps({'chat_id':chat_id}).encode(),headers=headers))
            try:
                with self.assertRaises(HTTPError) as e:post(chat['id'],'https://other.example')
                self.assertEqual(e.exception.code,403);self.assertIsNotNone(chats.get_chat(chat['id']))
                with self.assertRaises(HTTPError) as e:post('invalid')
                self.assertEqual(e.exception.code,400)
                with post(chat['id']) as r:self.assertTrue(json.load(r)['deleted'])
                with self.assertRaises(HTTPError) as e:post(chat['id'])
                self.assertEqual(e.exception.code,404)
            finally:app.shutdown();app.server_close();thread.join()

if __name__=='__main__':unittest.main()
