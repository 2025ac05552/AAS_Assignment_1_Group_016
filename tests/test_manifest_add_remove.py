
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from governance.versioning import compare_manifests

previous = {
    "artifacts": [
        {
            "path": "features/feature_a.json",
            "sha256": "hash_a",
            "version": "1.0"
        },
        {
            "path": "features/feature_b.json",
            "sha256": "hash_b",
            "version": "1.0"
        }
    ]
}

current = {
    "artifacts": [
        {
            "path": "features/feature_a.json",
            "sha256": "hash_a",
            "version": "1.0"
        },
        {
            "path": "features/feature_c.json",
            "sha256": "hash_c",
            "version": "1.0"
        }
    ]
}

changes = compare_manifests(previous, current)

print("MANIFEST ADD/REMOVE DETECTION TEST")
print("----------------------------------")
print("Added:", changes["added"])
print("Removed:", changes["removed"])
print("Modified:", changes["modified"])

passed = (
    changes["added"] == ["features/feature_c.json"]
    and changes["removed"] == ["features/feature_b.json"]
    and changes["modified"] == []
)

print("TEST STATUS:", "SUCCESS" if passed else "FAILED")
