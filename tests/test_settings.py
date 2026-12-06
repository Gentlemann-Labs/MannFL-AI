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
from mannfl_ai import ai, server

class SettingsTests(unittest.TestCase):
    def test_gui_values_override_environment_and_blank_keeps_key(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'LOCALAPPDATA':directory,'GEMINI_API_KEY':'env-key-123','MANNFL_AI_GEMINI_MODEL':'env-model'}, clear=True), patch.object(ai,'_load_dotenv'):
            self.assertEqual(ai._api_key(),'env-key-123')
            self.assertEqual(ai.get_model(),'env-model')
            ai.save_settings('stored-key-123','gemini-test')
            ai.save_settings('', 'gemini-other')
            self.assertEqual(ai._api_key(),'stored-key-123')
            self.assertEqual(ai.get_model(),'gemini-other')
            self.assertTrue((Path(directory)/'MannFLAI'/'settings.json').exists())
            ai.save_settings('AQ.example-key.with.dots')
            self.assertEqual(ai._api_key(),'AQ.example-key.with.dots')
            with self.assertRaises(ValueError): ai.save_settings('bad key')
            with self.assertRaises(ValueError): ai.save_settings('', '../bad-model')

    def test_http_settings_never_reveal_key_and_reject_foreign_origin(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'LOCALAPPDATA':directory,'no_proxy':'127.0.0.1,localhost'}, clear=True), patch.object(ai,'_load_dotenv'):
            app=ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
            thread=threading.Thread(target=app.serve_forever,daemon=True);thread.start()
            base='http://127.0.0.1:%d'%app.server_address[1]
            def request(path, payload=None, origin=None):
                headers={}
                if origin: headers['Origin']=origin
                if payload is not None: headers['Content-Type']='application/json'
                data=json.dumps(payload).encode() if payload is not None else None
                return urlopen(Request(base+path,data=data,headers=headers))
            try:
                with self.assertRaises(HTTPError) as err:
                    request('/api/v1/settings', {'api_key':'foreign-key-123'}, 'https://untrusted.example')
                self.assertEqual(err.exception.code,403)
                self.assertFalse(ai.is_configured())
                with request('/api/v1/settings', {'api_key':'private-key-123','model':'gemini-model'}) as res:
                    text=res.read().decode()
                self.assertNotIn('private-key-123',text)
                with request('/api/v1/settings') as res:
                    body=res.read().decode()
                self.assertNotIn('private-key-123',body)
                self.assertTrue(json.loads(body)['configured'])
                self.assertEqual(json.loads(body)['model'],'gemini-model')
            finally:
                app.shutdown();app.server_close();thread.join()

    def test_http_stop_returns_and_stops_only_this_server(self):
        app=ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
        thread=threading.Thread(target=app.serve_forever,daemon=True);thread.start()
        url='http://127.0.0.1:%d/api/v1/app/stop'%app.server_address[1]
        try:
            with urlopen(Request(url,data=b'{}',headers={'Content-Type':'application/json'})) as result:
                self.assertTrue(json.load(result)['stopping'])
            thread.join(timeout=2)
            self.assertFalse(thread.is_alive())
        finally:
            if thread.is_alive(): app.shutdown(); thread.join()
            app.server_close()

if __name__=='__main__': unittest.main()
