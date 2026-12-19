"""The app and the documentation must present the same measurements."""
from pathlib import Path
import unittest


class PublishedBenchmarks(unittest.TestCase):
    def test_packaged_reports_match_documentation(self):
        root = Path(__file__).resolve().parents[1]
        reports = list((root / "vulcaris/benchmarks").glob("*.json"))
        self.assertTrue(reports)
        for report in reports:
            with self.subTest(report=report.name):
                self.assertEqual(report.read_bytes(), (root / "docs/benchmarks" / report.name).read_bytes())
