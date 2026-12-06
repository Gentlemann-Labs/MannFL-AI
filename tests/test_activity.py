import unittest
from mannfl_ai.activity import DashboardLeases

class LeaseTests(unittest.TestCase):
    def setUp(self):
        self.time=0
        self.leases=DashboardLeases(timeout=15,startup_grace=45,empty_grace=4,clock=lambda:self.time)
        self.first='a'*32;self.second='b'*32
    def test_stops_after_last_dashboard_closes(self):
        self.leases.update(self.first,True);self.leases.update(self.second,True)
        self.leases.update(self.first,False);self.time=5
        self.assertFalse(self.leases.should_stop())
        self.leases.update(self.second,False);self.time=8
        self.assertFalse(self.leases.should_stop());self.time=9
        self.assertTrue(self.leases.should_stop())
    def test_lost_window_expires_and_reload_cancels_shutdown(self):
        self.leases.update(self.first,True);self.time=16
        self.assertFalse(self.leases.should_stop());self.time=19
        self.leases.update(self.second,True);self.time=20
        self.assertFalse(self.leases.should_stop())
        self.leases.update(self.second,False);self.time=24
        self.assertTrue(self.leases.should_stop())
    def test_no_window_stops_after_startup_grace(self):
        self.time=44;self.assertFalse(self.leases.should_stop())
        self.time=45;self.assertTrue(self.leases.should_stop())
    def test_invalid_token_rejected(self):
        with self.assertRaises(ValueError):self.leases.update('bad',True)

if __name__=='__main__': unittest.main()

class ManagedServerTests(unittest.TestCase):
    def test_last_dashboard_closes_managed_server(self):
        import json, socket, threading, time
        from unittest.mock import patch
        from urllib.request import Request, urlopen
        from mannfl_ai import server
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
        with patch.object(server.bridge,'start'), patch.object(server.bridge,'stop'), patch.object(server.track_receiver,'start'), patch.object(server.track_receiver,'stop'), patch.object(server.recorder,'stop'):
            thread=threading.Thread(target=server.run_server,kwargs={'port':port,'managed_by_plugin':True},daemon=True);thread.start()
            url='http://127.0.0.1:%d/api/v1/app/session'%port
            def post(active):
                request=Request(url,data=json.dumps({'token':'a'*32,'active':active}).encode(),headers={'Content-Type':'application/json'})
                with urlopen(request,timeout=1) as response:return json.load(response)
            try:
                deadline=time.monotonic()+3
                while True:
                    try: post(True);break
                    except OSError:
                        if time.monotonic()>deadline:raise
                        time.sleep(.05)
                self.assertTrue(thread.is_alive())
                post(False);thread.join(timeout=8)
                self.assertFalse(thread.is_alive(),'Managed server should exit after the last session leaves')
            finally:
                if thread.is_alive():
                    try:
                        request=Request('http://127.0.0.1:%d/api/v1/app/stop'%port,data=b'{}',headers={'Content-Type':'application/json'})
                        urlopen(request,timeout=1).close()
                    except OSError:pass
                    thread.join(timeout=3)
