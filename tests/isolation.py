"""Require live AppContainer coverage on Windows and probe optional POSIX workers."""
import os

from vulcaris.sandbox import verify_isolation_boundary


def require_isolation(test):
    status = verify_isolation_boundary()
    if not status.available and os.name != "nt":
        test.skipTest(f"{status.mechanism} unavailable on this host")
    test.assertTrue(status.available, status.detail)
    test.assertTrue(status.verified)
    test.assertTrue(status.network_blocked)
    test.assertTrue(status.user_files_blocked)
