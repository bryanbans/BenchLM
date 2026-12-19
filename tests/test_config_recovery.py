"""Config replacement preserves the prior settings when persistence fails."""
import tempfile
import json
import shutil
import subprocess
import threading
import unittest
import urllib.error
import urllib.request
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from vulcaris.storage import BenchConfig, load_config, save_config
from vulcaris.airlock import AIRLOCK
from vulcaris.engine import BenchEngine
from vulcaris.server import create_server
from tests.test_benchlm import _mock_hw


class ConfigRecoveryTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Requires Node for browser logic")
    def test_lock_error_refreshes_the_actual_guard_state(self):
        source = (Path(__file__).resolve().parents[1] / "vulcaris/ui/documents.js").read_text(encoding="utf-8")
        start = source.index("async function toggleAirlockLock(")
        end = source.index("async function toggleEphemeralSession(", start)
        js = """
const assert = require('node:assert/strict');
let airlockState, notice;
let calls = 0;
async function localRequest() { if (++calls === 1) throw Error('save failed'); return {airlock_locked:true}; }
function renderAirlockBadge(snap) { checkbox.checked = snap.airlock_locked; }
function sourceNotice(message) { notice = message; }
const checkbox = {checked:true, disabled:false};
""" + source[start:end] + """
toggleAirlockLock(checkbox).then(() => {
  assert.equal(checkbox.checked, true);
  assert.equal(checkbox.disabled, false);
  assert.equal(airlockState.airlock_locked, true);
  assert.equal(notice, 'save failed');
}).catch(e => { console.error(e); process.exitCode = 1; });
"""
        subprocess.run(["node", "-"], input=js.encode(), check=True, timeout=10)

    def test_failed_replace_preserves_settings_and_offline_lock(self):
        with tempfile.TemporaryDirectory() as root, patch.dict("os.environ", {"VULCARIS_HOME": root}):
            previous = BenchConfig(models_dir=root, airlock_locked=True, default_context=16384)
            path = save_config(previous)
            original = path.read_bytes()
            with patch("vulcaris.storage.os.replace", side_effect=OSError("interrupted replacement")):
                with self.assertRaises(OSError):
                    save_config(replace(previous, airlock_locked=False, default_context=8192))
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(load_config(), previous)
            self.assertEqual(list(Path(root).glob(".config-*.tmp")), [])

    def test_offline_lock_save_failure_keeps_guard_enabled_and_reports_error(self):
        with tempfile.TemporaryDirectory() as root, patch.dict("os.environ", {"VULCARIS_HOME": root}):
            cfg = BenchConfig(models_dir=root, airlock_locked=True)
            save_config(cfg)
            engine = BenchEngine(hardware=_mock_hw(16, 32), config=cfg)
            server, _ = create_server(port=0, engine=engine)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            url = f"http://127.0.0.1:{server.server_port}/api/airlock"
            try:
                req = urllib.request.Request(url, data=json.dumps({"airlock_locked": False}).encode(),
                                             headers={"Content-Type": "application/json"})
                with patch("vulcaris.server.save_config", side_effect=OSError("disk error")):
                    with self.assertRaises(urllib.error.HTTPError) as caught:
                        urllib.request.urlopen(req, timeout=5)
                self.assertEqual(caught.exception.code, 500)
                self.assertTrue(AIRLOCK.snapshot()["airlock_locked"])
                self.assertTrue(engine.config.airlock_locked)
                self.assertTrue(load_config().airlock_locked)
                with urllib.request.urlopen(req, timeout=5):
                    pass
                self.assertFalse(AIRLOCK.snapshot()["airlock_locked"])
                enable = urllib.request.Request(url, data=json.dumps({"airlock_locked": True}).encode(),
                                                headers={"Content-Type": "application/json"})
                with patch("vulcaris.server.save_config", side_effect=OSError("disk error")):
                    with self.assertRaises(urllib.error.HTTPError) as caught:
                        urllib.request.urlopen(enable, timeout=5)
                self.assertEqual(caught.exception.code, 500)
                self.assertTrue(AIRLOCK.snapshot()["airlock_locked"])
                self.assertTrue(engine.config.airlock_locked)
                self.assertFalse(load_config().airlock_locked)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(2)
                AIRLOCK.set_locked(False)
