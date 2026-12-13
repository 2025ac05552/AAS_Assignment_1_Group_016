
import hashlib
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = PROJECT_ROOT / "governance" / "version_manifest.json"

def calculate_sha256(path):
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


with MANIFEST_PATH.open("r", encoding="utf-8") as file:
    manifest = json.load(file)

verified = 0
missing = []
mismatched = []

for artifact in manifest["artifacts"]:
    path = PROJECT_ROOT / artifact["path"]

    if not path.exists():
        missing.append(artifact["path"])
        continue

    actual_hash = calculate_sha256(path)

    if actual_hash == artifact["sha256"]:
        verified += 1
    else:
        mismatched.append(artifact["path"])

print("GOVERNANCE HASH VERIFICATION")
print("----------------------------")
print("Total artifacts:", len(manifest["artifacts"]))
print("Verified hashes:", verified)
print("Missing files:", len(missing))
print("Hash mismatches:", len(mismatched))

if missing:
    print("Missing paths:", missing)

if mismatched:
    print("Mismatched paths:", mismatched)

passed = (
    verified == len(manifest["artifacts"])
    and not missing
    and not mismatched
)

print("TEST STATUS:", "SUCCESS" if passed else "FAILED")
