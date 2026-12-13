
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))

from governance.versioning import (
    build_manifest,
    compare_manifests
)

ARTIFACT_PATH = PROJECT_ROOT / "features" / "feature_rules.json"

if not ARTIFACT_PATH.exists():
    raise FileNotFoundError(ARTIFACT_PATH)

original_content = ARTIFACT_PATH.read_bytes()

try:
    previous_manifest = build_manifest()

    # Add a harmless temporary JSON property.
    data = json.loads(original_content.decode("utf-8-sig"))
    data["_temporary_test_marker"] = "change_detection_test"

    ARTIFACT_PATH.write_text(
        json.dumps(data, indent=2),
        encoding="utf-8"
    )

    current_manifest = build_manifest()

    changes = compare_manifests(
        previous_manifest,
        current_manifest
    )

    modified_paths = [
    Path(item["path"]).as_posix()
    for item in changes["modified"]
    ]

    detected = (
        "features/feature_rules.json" in modified_paths
    )

    print("MANIFEST CHANGE DETECTION TEST")
    print("------------------------------")
    print("Modified artifacts:", len(modified_paths))
    print("Test artifact detected:", detected)
    print("Detected paths:", modified_paths)

    print(
        "TEST STATUS:",
        "SUCCESS" if detected else "FAILED"
    )

finally:
    # Restore the exact original bytes, including any BOM.
    ARTIFACT_PATH.write_bytes(original_content)

    print("Original artifact restored:", 
          ARTIFACT_PATH.read_bytes() == original_content)
