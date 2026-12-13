
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from governance.versioning import comparison_hash

REPORT_PATH = (
    PROJECT_ROOT / "monitoring" / "drift_report.json"
)


def main():
    if not REPORT_PATH.exists():
        raise FileNotFoundError(REPORT_PATH)

    original_bytes = REPORT_PATH.read_bytes()

    try:
        original_data = json.loads(
            original_bytes.decode("utf-8")
        )

        # Test 1: Change only generated_at.
        original_hash = comparison_hash(REPORT_PATH)

        timestamp_test_data = original_data.copy()
        timestamp_test_data["generated_at"] = (
            "2099-01-01T00:00:00+00:00"
        )

        REPORT_PATH.write_text(
            json.dumps(timestamp_test_data, indent=2),
            encoding="utf-8"
        )

        timestamp_hash = comparison_hash(REPORT_PATH)

        timestamp_ignored = (
            original_hash == timestamp_hash
        )

        # Test 2: Change actual report content.
        content_test_data = original_data.copy()
        content_test_data["_temporary_test_marker"] = (
            "genuine_change_test"
        )

        REPORT_PATH.write_text(
            json.dumps(content_test_data, indent=2),
            encoding="utf-8"
        )

        content_hash = comparison_hash(REPORT_PATH)

        genuine_change_detected = (
            original_hash != content_hash
        )

        print("DRIFT REPORT COMPARISON TEST")
        print("----------------------------")
        print(
            "Timestamp-only change ignored:",
            timestamp_ignored
        )
        print(
            "Genuine content change detected:",
            genuine_change_detected
        )

        if timestamp_ignored and genuine_change_detected:
            print("TEST STATUS: SUCCESS")
        else:
            print("TEST STATUS: FAILED")
            raise SystemExit(1)

    finally:
        # Restore the exact original report.
        REPORT_PATH.write_bytes(original_bytes)

        print(
            "Original report restored:",
            REPORT_PATH.read_bytes() == original_bytes
        )


if __name__ == "__main__":
    main()
