import copy
import json
import tempfile
import unittest
from pathlib import Path
from service import Store, Conflict

FIXTURE = Path(__file__).resolve().parents[1] / "data/dependency.json"


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "state.sqlite3"
        self.store = Store(self.path)
        self.data = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.store.save(0, self.data)

    def tearDown(self):
        self.tmp.cleanup()

    def test_persistence_after_reopen(self):
        self.assertEqual(Store(self.path).state()["data"], self.data)

    def test_stale_workspace_is_rejected(self):
        with self.assertRaises(Conflict):
            self.store.save(0, self.data)
        self.assertEqual(self.store.state()["revision"], 1)

    def test_invalid_data_rolls_back(self):
        bad = copy.deepcopy(self.data)
        bad["tasks"][0]["dependencies"] = ["missing"]
        with self.assertRaises(ValueError):
            self.store.save(1, bad)
        self.assertEqual(self.store.state()["data"], self.data)
        self.assertEqual(self.store.state()["revision"], 1)

    def test_draft_is_not_confirmed_history(self):
        out = self.store.preview()
        self.assertEqual(out["result"]["status"], "ok")
        self.assertEqual(self.store.history(), [])
        self.assertEqual(out["result"]["schedule"][0]["id"], "Z_read")

    def test_confirm_is_idempotent(self):
        out = self.store.preview()
        for _ in range(2):
            self.store.confirm(out["id"])
        self.assertEqual(len(self.store.history()), 1)
        self.assertEqual(Store(self.path).plan(out["id"])["snapshot"], self.data)

    def test_changed_progress_invalidates_draft(self):
        out = self.store.preview()
        data = copy.deepcopy(self.data)
        data["tasks"][1]["status"] = "done"
        self.store.save(1, data)
        with self.assertRaises(Conflict):
            self.store.confirm(out["id"])
        replanned = self.store.preview()
        self.assertEqual({b["id"] for b in replanned["result"]["schedule"]}, {"A_report"})

    def test_confirmed_snapshot_is_immutable(self):
        out = self.store.preview()
        self.store.confirm(out["id"])
        data = copy.deepcopy(self.data)
        data["tasks"][0]["title"] = "new title"
        self.store.save(1, data)
        self.assertNotEqual(self.store.plan(out["id"])["snapshot"], data)

    def test_csv_requires_confirmation(self):
        out = self.store.preview()
        with self.assertRaises(ValueError):
            self.store.export_csv(out["id"])
        self.store.confirm(out["id"])
        self.assertIn("Z_read", self.store.export_csv(out["id"]))

    def test_csv_escapes_formula(self):
        data = copy.deepcopy(self.data)
        data["tasks"][0]["title"] = "=1+1"
        self.store.save(1, data)
        out = self.store.preview()
        self.store.confirm(out["id"])
        self.assertIn("'=1+1", self.store.export_csv(out["id"]))

    def test_partial_plan_keeps_remaining_minutes(self):
        self.store.save(1, json.loads(FIXTURE.with_name("short.json").read_text(encoding="utf-8")))
        out = self.store.preview()
        self.assertEqual(out["result"]["remaining_minutes"], {"DB01": 60})
        self.store.confirm(out["id"])
        self.assertEqual(self.store.plan(out["id"])["result"]["status"], "insufficient")

    def test_empty_input_does_not_create_draft(self):
        self.store.save(1, {"tasks": [], "windows": []})
        out = self.store.preview()
        self.assertEqual(out["result"]["status"], "no_pending")
        self.assertIsNone(out["id"])

    def test_unknown_deadline_asks_for_confirmation(self):
        data = copy.deepcopy(self.data)
        data["tasks"][0]["due"] = None
        self.store.save(1, data)
        self.assertEqual(self.store.preview()["result"]["status"], "needs_deadline")
