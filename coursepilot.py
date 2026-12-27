"""HW3 dependency-aware planning; the HW2 baseline is preserved byte-for-byte."""
import argparse
import json
import sys
from pathlib import Path
from baseline import coursepilot_hw2 as old

FIXTURES = Path(__file__).with_name("data")


def load_case(path):
    data = old.load_case(path)
    by_id = {t["id"]: t for t in data["tasks"]}
    for task in data["tasks"]:
        deps = task.get("dependencies", [])
        old.require(isinstance(deps, list) and all(isinstance(d, str) for d in deps),
                    "dependencies 須為任務 ID 字串陣列")
        old.require(len(deps) == len(set(deps)), "相依 ID 不可重複")
        old.require(all(d in by_id for d in deps), "相依任務不存在")
        task["dependencies"] = deps
    seen, active = set(), set()

    def visit(key):
        old.require(key not in active, "相依關係形成循環")
        if key in seen:
            return
        active.add(key)
        for dep in by_id[key]["dependencies"]:
            visit(dep)
        active.remove(key)
        seen.add(key)

    for key in by_id:
        visit(key)
    for task in data["tasks"]:
        old.require(task["status"] != "done" or
                    all(by_id[d]["status"] == "done" for d in task["dependencies"]),
                    "已完成任務仍有未完成前置任務，請確認狀態")
    # Completed predecessors are already satisfied before the planning horizon.
    for task in data["tasks"]:
        task["dependencies"] = [d for d in task["dependencies"] if by_id[d]["status"] != "done"]
    return data


def build_schedule(tasks, windows):
    left = {t["id"]: t["minutes"] // 30 for t in tasks}
    urgency = {t["id"]: old.timestamp(t["due"]) for t in tasks}
    # Propagate descendants' deadlines backwards until a fixed point.
    for _ in range(len(tasks)):
        changed = False
        for task in tasks:
            for dep in task.get("dependencies", []):
                if urgency[dep] > urgency[task["id"]]:
                    urgency[dep] = urgency[task["id"]]
                    changed = True
        if not changed:
            break
    blocks = []
    for start in sorted(old.dayslot_set(windows)):
        ready = [t for t in tasks if left[t["id"]] > 0
                 and all(left[d] == 0 for d in t.get("dependencies", []))
                 and start + old.STEP <= old.timestamp(t["due"])]
        if not ready:
            continue
        task = min(ready, key=lambda t: (urgency[t["id"]], old.timestamp(t["due"]), t["id"]))
        blocks.append({"id": task["id"], "start": start.isoformat(),
                       "end": (start + old.STEP).isoformat()})
        left[task["id"]] -= 1
    return blocks


def validate_schedule(tasks, windows, blocks):
    if (not isinstance(blocks, list) or any(
            not isinstance(b, dict) or not isinstance(b.get("id"), str)
            or not isinstance(b.get("start"), str) or not isinstance(b.get("end"), str)
            for b in blocks)):
        return {"valid": False, "errors": ["候選區塊格式不正確"],
                "remaining_minutes": {t["id"]: t["minutes"] for t in tasks}}
    result = old.validate_schedule(tasks, windows, blocks)
    if not result["valid"]:
        return result
    for task in tasks:
        own = [b for b in blocks if b.get("id") == task["id"]]
        if not own:
            continue
        for dep in task.get("dependencies", []):
            predecessors = [b for b in blocks if b.get("id") == dep]
            if (not predecessors or dep in result["remaining_minutes"] or
                    max(old.timestamp(b["end"]) for b in predecessors) >
                    min(old.timestamp(b["start"]) for b in own)):
                result["errors"].append(f"前置任務未完成或順序錯誤：{dep} -> {task['id']}")
    result["valid"] = not result["errors"]
    return result


class Agent(old.Agent):
    def call(self, tool, **args):
        replacement = {old.load_case: load_case, old.build_schedule: build_schedule,
                       old.validate_schedule: validate_schedule}
        if tool is old.load_case:
            self.record("decision", action="check_dependencies",
                        reason="檢查相依 ID、循環及完成狀態，再以已完成前置任務更新狀態")
        elif tool is old.build_schedule:
            self.record("decision", action="dependency_planning",
                        reason="只選前置已完成的任務；將子任務的較早期限傳遞給前置任務")
        elif tool is old.validate_schedule:
            self.record("decision", action="check_dependency_order",
                        reason="獨立檢查前置任務全部完成後，後續任務才能開始")
        return super().call(replacement.get(tool, tool), **args)


def main():
    parser = argparse.ArgumentParser(description="CoursePilot HW3")
    parser.add_argument("goal", choices=["tasks", "plan", "replan"])
    parser.add_argument("--case", default="success", choices=["success", "changed", "short", "unknown", "dependency"])
    parser.add_argument("--file", type=Path)
    args = parser.parse_args()
    out = Agent().run(args.goal, args.file or FIXTURES / f"{args.case}.json")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 2 if out["status"] in {"data_error", "invalid_schedule"} else 0


if __name__ == "__main__":
    sys.exit(main())
