"""Check important files before build/upload, without needing third-party packages."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
 "README.md", "Containerfile", ".containerignore", ".gitignore",
 ".github/workflows/podman.yml", "requirements.txt", "coursepilot.py", "server.py",
 "service.py", "experiment.py", "baseline/coursepilot_hw2.py", "baseline/coursepilot_hw3.py",
 "data/experiment_cases.json", "data/dependency.json", "web/index.html", "web/app.js",
 "web/style.css", "tests/test_service.py", "tests/test_http.py",
 "docs/Project_Plan_Final.pdf", "docs/Technical_Report.pdf", "docs/Self_Assessment.pdf",
 "docs/TRACEABILITY.md", "docs/DEMO.md", "docs/SUBMISSION.md",
]

if __name__ == "__main__":
    missing = [name for name in REQUIRED if not (ROOT / name).is_file()]
    if missing:
        raise SystemExit("Missing required files: " + ", ".join(missing))
    report = {"required_files": len(REQUIRED), "missing": [],
              "sha256": {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in REQUIRED}}
    (ROOT / "evidence/package-check.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Submission structure verified: {len(REQUIRED)} required files")
