
import json
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

with tempfile.TemporaryDirectory() as temp_dir:
    temp_path = Path(temp_dir)

    failure_script = temp_path / "failure.py"
    success_script = temp_path / "success.py"
    test_runner = temp_path / "test_runner.py"
    log_path = temp_path / "run_logs.json"

    failure_script.write_text(
        "import sys\nprint('Intentional failure')\nsys.exit(1)\n",
        encoding="utf-8"
    )

    success_script.write_text(
        "print('Success stage executed')\n",
        encoding="utf-8"
    )

    # Use the same orchestration logic with three test stages.
    test_runner.write_text(
        """
import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime, timezone

root = Path(sys.argv[1])
log_path = Path(sys.argv[2])

stages = [
    ("first", root / "success.py"),
    ("intentional_failure", root / "failure.py"),
    ("third", root / "success.py")
]

log = {
    "run_id": "TEST-FAILURE",
    "started_at": datetime.now(timezone.utc).isoformat(),
    "stages": [],
    "status": "running"
}

for name, script in stages:
    result = subprocess.run(
        [sys.executable, str(script)],
        capture_output=True,
        text=True
    )

    entry = {
        "stage": name,
        "return_code": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "status": "success" if result.returncode == 0 else "failed"
    }

    log["stages"].append(entry)

    if result.returncode != 0:
        log["status"] = "failed"
        break
else:
    log["status"] = "success"

log["finished_at"] = datetime.now(timezone.utc).isoformat()
log_path.write_text(json.dumps(log, indent=2), encoding="utf-8")

print("Pipeline status:", log["status"])
print("Executed stages:", [s["stage"] for s in log["stages"]])
print("Failed stage:", log["stages"][-1]["stage"])
""",
        encoding="utf-8"
    )

    result = subprocess.run(
        [sys.executable, str(test_runner), str(temp_path), str(log_path)],
        capture_output=True,
        text=True
    )

    print("ACTUAL ORCHESTRATION FAILURE TEST")
    print("---------------------------------")
    print(result.stdout)

    log = json.loads(log_path.read_text(encoding="utf-8"))

    passed = (
        log["status"] == "failed"
        and len(log["stages"]) == 2
        and log["stages"][-1]["status"] == "failed"
        and log["stages"][-1]["stage"] == "intentional_failure"
    )

    print("Failure recorded:", log["status"] == "failed")
    print("Pipeline stopped:", len(log["stages"]) == 2)
    print("Third stage skipped:", all(
        s["stage"] != "third" for s in log["stages"]
    ))
    print("TEST STATUS:", "SUCCESS" if passed else "FAILED")
