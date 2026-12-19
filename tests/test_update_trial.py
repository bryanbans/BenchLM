from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from vulcaris import update_trial as t
from vulcaris import updates as u


class UpdateTrialTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.home = root / "home"
        self.home.mkdir()
        self.versions = root / "Vulcaris" / "versions"
        for version in ("1.8.0", "1.9.0", "1.10.0", "2.0.0", "junk"):
            (self.versions / version).mkdir(parents=True)
            (self.versions / version / "Vulcaris.exe").write_bytes(b"")
        (self.versions / "1.9.5").mkdir()  # no executable: never offered
        for target, kw in ((t, dict(attribute="vulcaris_home", return_value=self.home)),
                           (t, dict(attribute="installed", return_value=True)),
                           (t, dict(attribute="__version__", new="1.10.0")),
                           (t.sys, dict(attribute="executable", new=str(self.versions / "1.10.0" / "Vulcaris.exe")))):
            name = kw.pop("attribute")
            mock = patch.object(target, name, **kw)
            mock.start()
            self.addCleanup(mock.stop)
        self.record = self.home / "last-update.txt"
        self.trial = self.home / "update-trial.txt"

    def updated(self, tag="v1.10.0"):
        self.record.write_text(f"{tag} {'0' * 64}", encoding="ascii")

    def test_previous_build_is_newest_earlier_with_executable(self):
        self.assertEqual(t.previous_build(), self.versions / "1.9.0")

    def test_previous_build_can_be_benchlm(self):
        folder = self.versions / "1.9.0"
        old = folder / "BenchLM.exe"
        (folder / "Vulcaris.exe").rename(old)
        self.assertEqual(t.previous_build(), folder)
        self.assertEqual(t.previous_executable(folder), old)

    def test_manual_install_and_other_versions_run_without_trial(self):
        with patch.object(t, "ask") as ask:
            self.assertTrue(t.begin())
            self.updated("v1.11.0")  # an update that did not activate: handled by updates.start
            self.assertTrue(t.begin())
            ask.assert_not_called()
        self.assertFalse(self.trial.exists())

    def test_first_start_then_confirm(self):
        self.updated()
        with patch.object(t, "ask") as ask:
            self.assertTrue(t.begin())
            ask.assert_not_called()
        self.assertTrue(self.trial.exists())
        t.confirm()
        self.assertFalse(self.trial.exists())
        self.assertFalse(self.record.exists())
        with patch.object(t, "ask") as ask:
            self.assertTrue(t.begin())
            ask.assert_not_called()

    def test_crash_before_window_offers_previous(self):
        self.updated()
        self.assertTrue(t.begin())  # then the process dies before confirm()
        with patch.object(t, "ask", return_value=True) as ask, patch.object(t.subprocess, "Popen") as launch:
            self.assertFalse(t.begin())
        ask.assert_called_once_with("1.9.0")
        self.assertEqual(launch.call_args.args[0], [str(self.versions / "1.9.0" / "Vulcaris.exe")])
        self.assertEqual(launch.call_args.kwargs["cwd"], self.versions / "1.9.0")
        self.assertTrue(self.record.exists())  # the next start asks again

    def test_retry_keeps_new_version(self):
        self.updated()
        self.trial.write_text("1")
        with patch.object(t, "ask", return_value=False), patch.object(t.subprocess, "Popen") as launch:
            self.assertTrue(t.begin())
        launch.assert_not_called()
        self.assertTrue(self.trial.exists())

    def test_no_previous_version_never_asks(self):
        self.updated()
        self.trial.write_text("1")
        with patch.object(t, "previous_build", return_value=None), patch.object(t, "ask") as ask:
            self.assertTrue(t.begin())
            self.assertFalse(t.failed())
        ask.assert_not_called()

    def test_startup_error_offers_previous_only_during_trial(self):
        with patch.object(t, "ask", return_value=True) as ask, patch.object(t.subprocess, "Popen") as launch:
            self.assertFalse(t.failed())
            self.updated()
            self.assertTrue(t.failed())
        ask.assert_called_once()
        launch.assert_called_once()

    def test_not_installed_is_untouched(self):
        self.updated()
        self.trial.write_text("1")
        with patch.object(t, "installed", return_value=False), patch.object(t, "ask") as ask:
            self.assertTrue(t.begin())
            self.assertFalse(t.failed())
            t.confirm()
        ask.assert_not_called()
        self.assertTrue(self.record.exists())

    def test_updater_keeps_record_until_window_loads(self):
        self.updated()
        with patch.object(u, "vulcaris_home", return_value=self.home), patch.object(u, "installed", return_value=True), \
                patch.object(u, "__version__", "1.10.0"), patch.object(u, "AIRLOCK") as airlock:
            airlock.locked = False
            manager = u.Updates()
            manager.start()
        self.assertEqual(manager.message, "Updated to v1.10.0.")
        self.assertIsNone(manager.blocked)
        self.assertTrue(self.record.exists())


if __name__ == "__main__":
    unittest.main()
