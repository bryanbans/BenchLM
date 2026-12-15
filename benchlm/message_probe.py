"""A private Windows message queue for measuring dispatch delay under local inference."""
import ctypes
from ctypes import wintypes
import math
from statistics import median
import threading
import time


def distribution(values):
    ordered = sorted(values)
    if not ordered:
        return None
    return dict(count=len(ordered), p50=round(median(ordered), 3),
                p95=round(ordered[math.ceil(.95 * len(ordered)) - 1], 3), maximum=round(ordered[-1], 3))


class MessageProbe:
    """Post only to our own queue. No keyboard, mouse or foreground window access."""
    def __init__(self):
        self.samples = []
        self.ready = threading.Event()
        self.stop = threading.Event()
        self.error = False
        self.receiver = threading.Thread(target=self._receive, daemon=True)
        self.sender = threading.Thread(target=self._send, daemon=True)
        user = ctypes.WinDLL("user32", use_last_error=True)
        self.post = user.PostThreadMessageW
        self.post.argtypes = (wintypes.DWORD, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t)
        self.post.restype = wintypes.BOOL
        self.user = user

    def _receive(self):
        msg = wintypes.MSG()
        self.user.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
        self.tid = threading.get_native_id()
        self.ready.set()
        while True:
            status = self.user.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if status <= 0:
                self.error |= status < 0
                return
            if msg.message == 0x8001:
                now = time.perf_counter_ns()
                self.samples.append((now, (now - msg.wParam) / 1e6, (now - msg.lParam) / 1e6))

    def _send(self):
        while True:
            due = time.perf_counter_ns() + 20_000_000
            if self.stop.wait(.020):
                return
            if not self.post(self.tid, 0x8001, time.perf_counter_ns(), due):
                self.error = True
                return

    def __enter__(self):
        self.receiver.start()
        if not self.ready.wait(3):
            raise RuntimeError("Could not start Windows message probe.")
        self.start = time.perf_counter_ns()
        self.sender.start()
        return self

    def __exit__(self, kind, value, traceback):
        self.stop.set()
        self.sender.join(2)
        if not self.post(self.tid, 0x0012, 0, 0):  # WM_QUIT
            self.error = True
        self.receiver.join(2)
        if kind is None and (self.error or self.receiver.is_alive() or self.sender.is_alive()
                             or len(self.samples) < 20):
            raise RuntimeError("Incomplete Windows message sample.")

    def summary(self):
        stamps = [self.start] + [x[0] for x in self.samples]
        gaps = [(b-a) / 1e6 for a, b in zip(stamps, stamps[1:])]
        return dict(dispatch_ms=distribution([x[1] for x in self.samples]),
                    wake_and_dispatch_lateness_ms=distribution([x[2] for x in self.samples]),
                    interval_ms=distribution(gaps), gaps_over_50_ms=sum(x > 50 for x in gaps))
