"""Tests des six scénarios advanced Harmonie."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import scenario_suite


class AdvancedScenarioTests(unittest.TestCase):
    def test_all_six_scenarios(self):
        report = scenario_suite.run_suite()
        self.assertEqual(report["total"], 6)
        self.assertEqual(report["failed"], 0, report["results"])
        self.assertEqual(report["success_rate"], 100.0)
        self.assertEqual(
            {result["scenario"] for result in report["results"]},
            {name for name, _ in scenario_suite.SCENARIOS},
        )


if __name__ == "__main__":
    unittest.main()
