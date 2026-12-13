
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from monitoring.quality_monitor import compare_profiles

BASELINE_PATH = PROJECT_ROOT / "monitoring" / "drift_baseline.json"

with open(BASELINE_PATH, "r", encoding="utf-8") as file:
    baseline = json.load(file)

# Create an artificial current profile.
current = json.loads(json.dumps(baseline))

# Increase the mean by 50% to simulate feature drift.
current["features"]["weekly_available_hours"]["mean"] *= 1.5

comparisons, alerts = compare_profiles(baseline, current)

print("ARTIFICIAL DRIFT DETECTION TEST")
print("--------------------------------")

for item in comparisons:
    if item["feature"] == "weekly_available_hours":
        print("Feature:", item["feature"])
        print("Baseline mean:", item["baseline_mean"])
        print("Artificial current mean:", item["current_mean"])
        print("Relative mean change:", item["relative_mean_change"])
        print("Status:", item["status"])

print("Drift alerts:", alerts)

if "weekly_available_hours" in alerts:
    print("TEST STATUS: SUCCESS")
else:
    print("TEST STATUS: FAILED")
