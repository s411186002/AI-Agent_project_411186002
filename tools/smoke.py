"""Real HTTP walkthrough; saves observable evidence, with restart check support."""
import argparse
import json
from pathlib import Path
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8765")
    parser.add_argument("--output", type=Path, default=Path("evidence/http-smoke.json"))
    parser.add_argument("--check-persistence", action="store_true")
    args = parser.parse_args()
    events = []

    def request(path, data=None, token=None):
        req = Request(args.url + path, data=None if data is None else json.dumps(data).encode(),
                      headers={} if token is None else {"X-CoursePilot":token, "Content-Type":"application/json"})
        with urlopen(req, timeout=5) as response:
            raw = response.read()
            events.append({"path":path,"status":response.status,"bytes":len(raw)})
            return json.loads(raw) if "application/json" in response.headers["Content-Type"] else raw

    state = request("/api/state")
    if args.check_persistence:
        assert len(state["data"]["tasks"]) == 2
        assert request("/api/history")
    else:
        data = json.loads((Path(__file__).resolve().parents[1] / "data/dependency.json").read_text(encoding="utf-8"))
        state = request("/api/state", {"revision":state["revision"],"data":data}, state["token"])
        token = request("/api/state")["token"]
        draft = request("/api/preview", {}, token)
        assert draft["result"]["status"] == "ok"
        assert draft["result"]["schedule"][0]["id"] == "Z_read"
        confirmed = request("/api/confirm", {"id":draft["id"]}, token)
        assert confirmed["confirmed"]
        csv = request("/api/export?id=" + draft["id"])
        assert b"Z_read" in csv
        assert request("/api/history")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"passed":True,"events":events}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("HTTP walkthrough passed")


if __name__ == "__main__":
    main()
