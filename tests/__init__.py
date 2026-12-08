"""Test package. Every test run uses a throwaway BenchLM home so no test can change a real ~/.benchlm."""

import atexit
import os
import shutil
import tempfile

if not os.environ.get("BENCHLM_TEST_HOME_ISOLATED"):
    _home = tempfile.mkdtemp(prefix="benchlm-test-home-")
    os.environ["BENCHLM_HOME"] = _home
    os.environ["BENCHLM_TEST_HOME_ISOLATED"] = "1"
    atexit.register(shutil.rmtree, _home, ignore_errors=True)
