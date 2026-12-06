"""Paired before/after experiment with an independent output checker."""
import argparse
import csv
import hashlib
import json
import platform
import statistics
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from time import perf_counter
from baseline.coursepilot_hw2 import Agent as Before
from coursepilot import Agent as After

ROOT = Path(__file__).parent


def check(case, result):
    # This checker deliberately imports neither production scheduler nor validator.
    if result["status"] != case["expected_status"]:
        return False
    if result["status"] not in ("ok", "insufficient"):
        return True
    tasks = {t["id"]: t for t in case["input"]["tasks"]}
    blocks = result.get("schedule", [])
    used, minutes = set(), {}
    for block in blocks:
        try:
            task = tasks[block["id"]]
            start, end = datetime.fromisoformat(block["start"]), datetime.fromisoformat(block["end"])
            if task["status"] != "pending" or start in used or end - start != timedelta(minutes=30):
                return False
            if end > datetime.fromisoformat(task["due"]) or not any(
                datetime.fromisoformat(w["start"]) <= start < end <= datetime.fromisoformat(w["end"])
                for w in case["input"]["windows"]):
                return False
            used.add(start)
            minutes[task["id"]] = minutes.get(task["id"], 0) + 30
        except (KeyError, ValueError, TypeError):
            return False
    for task in tasks.values():
        if task["status"] == "done":
            continue
        own = [b for b in blocks if b["id"] == task["id"]]
        count = minutes.get(task["id"], 0)
        if count > task["minutes"] or (result["status"] == "ok" and count != task["minutes"]):
            return False
        if result.get("remaining_minutes", {}).get(task["id"], 0) != task["minutes"] - count:
            return False
        for dep in task.get("dependencies", []):
            if not own or tasks[dep]["status"] == "done":
                continue
            prior = [b for b in blocks if b["id"] == dep]
            if minutes.get(dep, 0) != tasks[dep]["minutes"] or not prior:
                return False
            if max(datetime.fromisoformat(b["end"]) for b in prior) > min(
                    datetime.fromisoformat(b["start"]) for b in own):
                return False
    return True


def run(output, repeats=5):
    output.mkdir(parents=True, exist_ok=True)
    cases = json.loads((ROOT / "data/experiment_cases.json").read_text(encoding="utf-8"))
    rows, traces = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for index, case in enumerate(cases):
            path = Path(tmp) / (case["id"] + ".json")
            path.write_text(json.dumps(case["input"]), encoding="utf-8")
            measures = {"before": [], "after": []}
            results = {}
            for repeat in range(repeats):
                order = [("before", Before), ("after", After)]
                if (repeat + index) % 2:
                    order.reverse()
                for name, cls in order:
                    start = perf_counter()
                    result = cls().run(case["goal"], path)
                    elapsed = (perf_counter() - start) * 1000
                    measures[name].append(elapsed)
                    passed = check(case, result)
                    results.setdefault(name, []).append(passed)
                    # Normalize temp paths so evidence does not depend on local usernames.
                    for event in result["trace"]:
                        if event["event"] == "tool_call" and "path" in event["input"]:
                            event["input"]["path"] = path.name
                    traces.append(dict(case=case["id"], variant=name, repeat=repeat,
                                       passed=passed, latency_ms=elapsed, result=result))
            for name in ("before", "after"):
                matching = [t for t in traces if t["case"] == case["id"] and t["variant"] == name]
                rows.append(dict(case=case["id"], group=case["group"], variant=name,
                    expected=case["expected_status"], actual=matching[0]["result"]["status"],
                    pass_count=sum(results[name]), repeats=repeats,
                    pass_all=all(results[name]), mean_ms=statistics.mean(measures[name]),
                    tool_calls=sum(e["event"] == "tool_call" for e in matching[0]["result"]["trace"])))
    summary = dict(python=sys.version, platform=platform.platform(), repeats=repeats,
        dataset_sha256=hashlib.sha256((ROOT / "data/experiment_cases.json").read_bytes()).hexdigest(),
        baseline_sha256=hashlib.sha256((ROOT / "baseline/coursepilot_hw2.py").read_bytes()).hexdigest())
    for variant in ("before", "after"):
        group = [r for r in rows if r["variant"] == variant]
        summary[variant] = dict(passed=sum(r["pass_all"] for r in group), total=len(group),
            dependency_passed=sum(r["pass_all"] for r in group if r["group"] == "dependency"),
            control_passed=sum(r["pass_all"] for r in group if r["group"] == "control"),
            mean_ms=statistics.mean(r["mean_ms"] for r in group),
            mean_tool_calls=statistics.mean(r["tool_calls"] for r in group))
    (output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (output / "traces.json").write_text(json.dumps(traces, ensure_ascii=False, indent=2), encoding="utf-8")
    with (output / "results.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if summary["after"]["passed"] != len(cases):
        raise SystemExit("Enhanced Agent did not pass all experiment cases")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "evidence")
    args = parser.parse_args()
    run(args.output)
