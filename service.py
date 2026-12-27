"""Single-user transactional application service; no external dependencies."""
import csv
import io
import json
import sqlite3
import tempfile
import uuid
from contextlib import contextmanager
from pathlib import Path
from coursepilot import Agent, load_case


class Conflict(ValueError):
    pass


def validate_input(data):
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "input.json"
        path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False), encoding="utf-8")
        load_case(path)
    return data


class Store:
    def __init__(self, path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS state (
                id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL, data TEXT NOT NULL);
            INSERT OR IGNORE INTO state VALUES(1,0,'{"tasks":[],"windows":[]}');
            CREATE TABLE IF NOT EXISTS plans (
                id TEXT PRIMARY KEY, revision INTEGER NOT NULL, snapshot TEXT NOT NULL,
                result TEXT NOT NULL, confirmed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')));
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def state(self):
        with self.connect() as db:
            row = db.execute("SELECT * FROM state WHERE id=1").fetchone()
        return {"revision": row["revision"], "data": json.loads(row["data"])}

    def save(self, revision, data):
        if type(revision) is not int:
            raise ValueError("revision 須為整數")
        validate_input(data)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            updated = db.execute("UPDATE state SET revision=revision+1,data=? WHERE id=1 AND revision=?",
                                 (json.dumps(data, ensure_ascii=False), revision))
            if updated.rowcount != 1:
                raise Conflict("資料已更新，請重新載入再操作")
        return self.state()

    def preview(self):
        state = self.state()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "workspace.json"
            path.write_text(json.dumps(state["data"], ensure_ascii=False), encoding="utf-8")
            result = Agent().run("plan", path)
        for event in result["trace"]:
            if event["event"] == "tool_call" and "path" in event["input"]:
                event["input"]["path"] = "workspace.json"
        plan_id = None
        if result["status"] in ("ok", "insufficient"):
            plan_id = uuid.uuid4().hex
            with self.connect() as db:
                db.execute("INSERT INTO plans(id,revision,snapshot,result) VALUES(?,?,?,?)",
                    (plan_id, state["revision"], json.dumps(state["data"], ensure_ascii=False),
                     json.dumps(result, ensure_ascii=False)))
        return {"id": plan_id, "revision": state["revision"], "result": result}

    def confirm(self, plan_id):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            plan = db.execute("SELECT * FROM plans WHERE id=?", (plan_id,)).fetchone()
            if plan is None:
                raise ValueError("找不到排程草稿")
            # Repeated confirmation has no further side effect.
            if not plan["confirmed"]:
                revision = db.execute("SELECT revision FROM state WHERE id=1").fetchone()[0]
                if revision != plan["revision"]:
                    raise Conflict("資料或進度已變更，請產生新的草稿")
                db.execute("UPDATE plans SET confirmed=1 WHERE id=?", (plan_id,))
        return self.plan(plan_id)

    def plan(self, plan_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM plans WHERE id=?", (plan_id,)).fetchone()
        if row is None:
            raise ValueError("找不到計畫")
        return {**dict(row), "snapshot": json.loads(row["snapshot"]), "result": json.loads(row["result"])}

    def history(self):
        with self.connect() as db:
            rows = db.execute("SELECT id,revision,confirmed,created_at FROM plans WHERE confirmed=1 "
                              "ORDER BY created_at DESC,rowid DESC LIMIT 100").fetchall()
        return [dict(row) for row in rows]

    def export_csv(self, plan_id):
        plan = self.plan(plan_id)
        if not plan["confirmed"]:
            raise ValueError("請先確認草稿再匯出")
        tasks = {t["id"]: t for t in plan["snapshot"]["tasks"]}
        output = io.StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(["任務ID", "任務名稱", "開始時間", "結束時間", "資料來源"])
        # Prevent spreadsheet formula interpretation in user supplied fields.
        def safe(value):
            text = str(value)
            return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text
        for block in plan["result"].get("schedule", []):
            task = tasks[block["id"]]
            writer.writerow([safe(task["id"]), safe(task["title"]), block["start"], block["end"], safe(task["source"])])
        return "\ufeff" + output.getvalue()
