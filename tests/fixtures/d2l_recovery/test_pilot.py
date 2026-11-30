import unittest
from pathlib import Path


class PilotTests(unittest.TestCase):
    def test_synthetic_workspace(self):
        root = Path(__file__).resolve().parent
        text = (root / "README.md").read_text(encoding="ascii").splitlines()
        self.assertEqual(text[:2], ["# D2-L synthetic fixture", ""])
        self.assertIn(text[2], ("Qualification state: PENDING", "Qualification state: PREPARED"))
        self.assertEqual(len(text), 3)
        self.assertTrue((root / "fixture.experimentspec").read_text(encoding="utf-8").startswith(
            "EXPERIMENT: LTIFixedDoseDatasets"))
