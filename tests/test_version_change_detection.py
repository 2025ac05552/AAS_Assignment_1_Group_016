
import hashlib
import tempfile
from pathlib import Path

def calculate_sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


with tempfile.TemporaryDirectory() as temp_dir:
    test_file = Path(temp_dir) / "sample_artifact.json"

    test_file.write_text(
        '{"feature_version": "1.0"}',
        encoding="utf-8"
    )

    original_hash = calculate_sha256(test_file)

    # Simulate an artifact update.
    test_file.write_text(
        '{"feature_version": "1.1"}',
        encoding="utf-8"
    )

    updated_hash = calculate_sha256(test_file)

    print("VERSION CHANGE DETECTION TEST")
    print("-----------------------------")
    print("Original hash:", original_hash)
    print("Updated hash:", updated_hash)
    print("Hash changed:", original_hash != updated_hash)

    if original_hash != updated_hash:
        print("TEST STATUS: SUCCESS")
    else:
        print("TEST STATUS: FAILED")
