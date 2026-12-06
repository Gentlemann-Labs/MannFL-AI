"""Track dashboard leases for plugin-managed companion shutdown."""
import threading
import time


class DashboardLeases:
    def __init__(self, timeout=90.0, startup_grace=45.0, empty_grace=4.0, clock=time.monotonic):
        self.lock = threading.Lock()
        self.clock = clock
        self.timeout = timeout
        self.startup_grace = startup_grace
        self.empty_grace = empty_grace
        self.started = clock()
        self.ever_active = False
        self.empty_since = None
        self.leases = {}

    def update(self, token, active):
        if not isinstance(token, str) or len(token) != 32 or any(c not in '0123456789abcdef' for c in token):
            raise ValueError('Invalid dashboard session')
        if not isinstance(active, bool):
            raise ValueError('Invalid session state')
        with self.lock:
            now = self.clock()
            if active:
                if token not in self.leases and len(self.leases) >= 64:
                    raise ValueError('Too many dashboard sessions')
                self.ever_active = True
                self.leases[token] = now
                self.empty_since = None
            else:
                self.leases.pop(token, None)
                if self.ever_active and not self.leases and self.empty_since is None:
                    self.empty_since = now

    def should_stop(self):
        with self.lock:
            now = self.clock()
            self.leases = {k: t for k, t in self.leases.items() if now - t < self.timeout}
            if self.leases:
                self.empty_since = None
                return False
            if not self.ever_active:
                return now - self.started >= self.startup_grace
            if self.empty_since is None:
                self.empty_since = now
            return now - self.empty_since >= self.empty_grace
