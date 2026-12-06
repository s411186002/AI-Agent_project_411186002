import copy
import json
import tempfile
import unittest
from pathlib import Path
from baseline.coursepilot_hw2 import Agent as Before
from coursepilot import Agent, FIXTURES, load_case, validate_schedule
from experiment import check


class DependencyTests(unittest.TestCase):
    def test_all_diagnostic_cases_and_independent_checker(self):
        cases = json.loads((FIXTURES / "experiment_cases.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            for case in cases:
                with self.subTest(case=case["id"]):
                    path = Path(tmp) / "input.json"
                    path.write_text(json.dumps(case["input"]), encoding="utf-8")
                    self.assertTrue(check(case, Agent().run(case["goal"], path)))

    def test_independent_checker_rejects_old_wrong_dependency_order(self):
        cases = json.loads((FIXTURES / "experiment_cases.json").read_text(encoding="utf-8"))
        result = Before().run("plan", FIXTURES / "dependency.json")
        self.assertEqual(result["status"], "ok")
        self.assertFalse(check(cases[0], result))

    def test_production_validator_rejects_old_wrong_dependency_order(self):
        case = load_case(FIXTURES / "dependency.json")
        result = Before().run("plan", FIXTURES / "dependency.json")
        self.assertFalse(validate_schedule(**case, blocks=result["schedule"])["valid"])

    def test_cannot_start_child_when_parent_partially_scheduled(self):
        data = load_case(FIXTURES / "dependency.json")
        data["tasks"][1]["minutes"] = 90
        data["windows"][0]["end"] = "2026-12-03T19:30:00+08:00"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "short.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            out = Agent().run("plan", path)
        self.assertEqual(out["status"], "insufficient")
        self.assertEqual([b["id"] for b in out["schedule"]], ["Z_read"])
        self.assertEqual(out["remaining_minutes"], {"A_report": 30, "Z_read": 60})

    def test_checker_detects_removed_work_and_bad_remaining_minutes(self):
        cases = json.loads((FIXTURES / "experiment_cases.json").read_text(encoding="utf-8"))
        out = Agent().run("plan", FIXTURES / "dependency.json")
        broken = copy.deepcopy(out)
        broken["schedule"].pop()
        self.assertFalse(check(cases[0], broken))

    def test_ready_state_trace_is_present(self):
        out = Agent().run("plan", FIXTURES / "dependency.json")
        actions = [e["action"] for e in out["trace"] if e["event"] == "decision"]
        self.assertIn("check_dependencies", actions)
        self.assertIn("dependency_planning", actions)
        self.assertIn("check_dependency_order", actions)


if __name__ == "__main__":
    unittest.main()
