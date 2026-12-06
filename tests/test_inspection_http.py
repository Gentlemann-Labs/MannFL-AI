import json
import os
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from mannfl_ai import server, chats

class InspectionHTTPTests(unittest.TestCase):
    def test_read_and_attach_plugin_inspection(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'LOCALAPPDATA':directory}):
            chat=chats.create_chat('song')
            app=ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
            thread=threading.Thread(target=app.serve_forever,daemon=True);thread.start()
            base='http://127.0.0.1:%d'%app.server_address[1]
            def post(path,body):
                with urlopen(Request(base+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})) as response: return json.load(response)
            try:
                inspection={'track':3,'slot':1,'name':'Example EQ','parameters':[{'name':'Gain','value':0.5}], 'coverage':{'complete':False}}
                with patch.object(server.bridge,'inspect_mixer_plugin',return_value=inspection) as read, patch.object(server,'generate_reply',return_value='Consider a small change.') as provider:
                    result=post('/api/v1/plugin/inspect',{'track':3,'slot':1})
                    read.assert_called_once_with(3,1)
                    self.assertIn('captured_at',result['inspection'])
                    data=post('/api/v1/chat/send',{'chat_id':chat['id'],'text':'How is my EQ?', 'inspection_id':result['inspection_id']})
                    self.assertEqual(provider.call_args.kwargs['plugin_inspection']['name'],'Example EQ')
                    self.assertIn('Plugin settings inspection',data['chat']['messages'][0]['attachments'])
                    with self.assertRaises(HTTPError) as err: post('/api/v1/chat/send',{'chat_id':chat['id'],'text':'check','inspection_id':'0'*32})
                    self.assertEqual(err.exception.code,400)
            finally:
                app.shutdown();app.server_close();thread.join();server.INSPECTIONS.clear()

if __name__=='__main__': unittest.main()
