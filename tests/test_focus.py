import json
import unittest
from unittest.mock import patch
from mannfl_ai import ai

class Response:
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def read(self): return json.dumps({'candidates':[{'content':{'parts':[{'text':'Try a take.'}]}}]}).encode()

class FocusTests(unittest.TestCase):
    def test_vocal_guidance_and_audio_are_sent_to_gemini(self):
        with patch.object(ai, '_api_key', return_value='test-key'), patch.object(ai, 'urlopen', return_value=Response()) as provider:
            result=ai.generate_reply([{'role':'user','content':'Help my vocal'}], audio={'mime_type':'audio/wav','data':'YWJj'}, analysis_focus='vocals')
        self.assertEqual(result, 'Try a take.')
        data=json.loads(provider.call_args.args[0].data)
        parts=data['contents'][-1]['parts']
        self.assertTrue(any('recording technique' in x.get('text','') for x in parts))
        self.assertTrue(any(x.get('inline_data',{}).get('data')=='YWJj' for x in parts))
        self.assertTrue(any('not heard' in x.get('text','') for x in parts))

if __name__=='__main__': unittest.main()
