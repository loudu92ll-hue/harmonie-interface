"""Tests du catalogue et de la simulation des 50 profils."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import profile_simulation as simulation


class ProfileSimulationTests(unittest.TestCase):
    def test_catalog_contains_50_fictional_profiles(self):
        self.assertEqual(len(simulation.CASES), 50)
        self.assertEqual(sum(case.integration for case in simulation.CASES), 25)
        self.assertEqual(len({case.profile_id for case in simulation.CASES}), 50)
        for case in simulation.CASES:
            self.assertTrue(case.nationality)
            self.assertGreaterEqual(case.age, 18)
            self.assertIn(case.gender, {"féminin", "masculin"})
            self.assertTrue(case.psychology)
            self.assertTrue(case.question)
            self.assertTrue(case.mechanic)
            self.assertIsInstance(case.expected, dict)

    def test_mock_simulation_passes_all_profiles(self):
        report = simulation.run_simulation()
        self.assertEqual(report["total"], 50)
        self.assertEqual(report["integration_total"], 25)
        self.assertEqual(report["general_total"], 25)
        self.assertEqual(report["failed"], 0)
        self.assertEqual(report["integration_passed"], 25)
        self.assertEqual(report["success_rate"], 100.0)


if __name__ == "__main__":
    unittest.main()
