import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from vulcaris.storage import vulcaris_home


class ProfileCompatibilityTests(unittest.TestCase):
    def test_reuse_existing_data_without_moving_it(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, clear=True):
            root = Path(tmp)
            with patch.object(Path, "home", return_value=root):
                old, new = root / ".benchlm", root / ".vulcaris"
                old.mkdir()
                self.assertEqual(vulcaris_home(), old)
                self.assertFalse(new.exists())
                new.mkdir()
                self.assertEqual(vulcaris_home(), new)
                os.environ["BENCHLM_HOME"] = str(root / "custom")
                self.assertEqual(vulcaris_home(), root / "custom")
                os.environ["VULCARIS_HOME"] = str(root / "override")
                self.assertEqual(vulcaris_home(), root / "override")

    def test_clean_install(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, clear=True):
            with patch.object(Path, "home", return_value=Path(tmp)):
                self.assertEqual(vulcaris_home(), Path(tmp) / ".vulcaris")
