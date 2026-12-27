"""Save the standard test log plus machine-readable per-test outcomes."""
import csv
import json
import platform
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class Recorded(unittest.TextTestResult):
    def startTest(self, test):
        super().startTest(test)
        self.rows.append({"test": test.id(), "expected": "pass", "actual": "running"})

    def addSuccess(self, test):
        super().addSuccess(test)
        self.rows[-1]["actual"] = "pass"

    def addError(self, test, err):
        super().addError(test, err)
        self.rows[-1]["actual"] = "error"

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.rows[-1]["actual"] = "fail"

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self.rows[-1]["actual"] = "subtest failure"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.rows = []


if __name__ == "__main__":
    out = ROOT / "evidence"
    out.mkdir(exist_ok=True)
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    with (out / "tests.txt").open("w", encoding="utf-8") as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2, resultclass=Recorded).run(suite)
    report = {"python":sys.version,"platform":platform.platform(),"total":result.testsRun,
              "passed":sum(r["actual"]=="pass" for r in result.rows),
              "successful":result.wasSuccessful(),"cases":result.rows}
    (out / "test-results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    with (out / "test-results.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["test","expected","actual"])
        writer.writeheader()
        writer.writerows(result.rows)
    print(f"Tests: {report['passed']}/{report['total']}")
    raise SystemExit(0 if result.wasSuccessful() else 1)
