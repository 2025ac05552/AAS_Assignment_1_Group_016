
import hashlib
import json
import sys
from pathlib import Path
from datetime import datetime, timezone

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.project_io import load_settings

MANIFEST_PATH = PROJECT_ROOT / "governance" / "version_manifest.json"
HISTORY_DIR = PROJECT_ROOT / "governance" / "manifest_history"
CHANGE_REPORT_PATH = (
    PROJECT_ROOT / "governance" / "version_change_report.json"
)


def sha256(path):
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def comparison_hash(path):
    """
    Generate a hash for meaningful change detection.

    For drift_report.json, ignore only the generated_at timestamp.
    The original SHA-256 hash is still preserved separately.
    """

    relative_path = path.relative_to(PROJECT_ROOT).as_posix()

    if relative_path == "monitoring/drift_report.json":
        try:
            content = json.loads(path.read_text(encoding="utf-8"))

            # Ignore volatile report-generation metadata.
            content.pop("generated_at", None)

            normalized_content = json.dumps(
                content,
                sort_keys=True,
                separators=(",", ":")
            )

            return hashlib.sha256(
                normalized_content.encode("utf-8")
            ).hexdigest()

        except (json.JSONDecodeError, OSError, TypeError):
            # Fall back to the actual file hash if parsing fails.
            pass

    return sha256(path)


def get_artifact_version(path, settings):
    name = path.name.lower()

    if "feature" in name:
        return settings.get("feature_version", "1.0")

    if "plan" in name:
        return settings.get("plan_version", "1.0")

    if "schedule" in name:
        return settings.get("schedule_version", "1.0")

    return "1.0"


def build_manifest():
    settings = load_settings()

    candidates = [
        PROJECT_ROOT / "config" / "settings.json",
        PROJECT_ROOT / "features" / "feature_definitions.py",
        PROJECT_ROOT / "features" / "feature_rules.json",
        PROJECT_ROOT / "features" / "feature_engineering.py",
        PROJECT_ROOT / "planning" / "plan_generator.py",
        PROJECT_ROOT / "planning" / "evaluation_workflow.py",
        PROJECT_ROOT / "scheduling" / "schedule_generator.py",
        PROJECT_ROOT / "scheduling" / "schedule_history.json",
        PROJECT_ROOT / "scheduling" / "input_state.json",
        PROJECT_ROOT / "monitoring" / "quality_monitor.py",
        PROJECT_ROOT / "monitoring" / "drift_baseline.json",
        PROJECT_ROOT / "monitoring" / "drift_report.json",
    ]

    candidates += sorted(
        (PROJECT_ROOT / "data" / "silver").rglob("*.json")
    )

    operational_files = [
        "learning_plans.json",
        "evaluation_queue.json",
        "training_schedule.json",
        "training_schedule_summary.json",
        "schedule_timeline_diff.json",
    ]

    operational_dir = PROJECT_ROOT / "data" / "operational_store"

    candidates += [
        operational_dir / name for name in operational_files
    ]

    schedule_versions_dir = operational_dir / "schedule_versions"

    if schedule_versions_dir.exists():
        candidates += sorted(
            schedule_versions_dir.rglob("*.json")
        )

    artifacts = []

    for path in candidates:
        if not path.exists():
            continue

        artifacts.append({
            "path": path.relative_to(PROJECT_ROOT).as_posix(),
            "sha256": sha256(path),
            "comparison_hash": comparison_hash(path),
            "version": get_artifact_version(path, settings)
        })

    return {
        "manifest_version": "1.0",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "settings": settings,
        "artifacts": artifacts
    }


def artifact_map(manifest):
    """
    Use comparison_hash for change detection.

    Older manifests without comparison_hash remain supported:
    their original sha256 is used as a fallback.
    """

    return {
        item["path"]: {
            "comparison_hash": item.get(
                "comparison_hash",
                item["sha256"]
            ),
            "version": item["version"]
        }
        for item in manifest.get("artifacts", [])
    }


def compare_manifests(previous, current):
    old = artifact_map(previous)
    new = artifact_map(current)

    added = []
    modified = []
    removed = []

    for path in sorted(new):
        if path not in old:
            added.append(path)

        elif new[path] != old[path]:
            modified.append({
                "path": path,
                "previous": old[path],
                "current": new[path]
            })

    for path in sorted(old):
        if path not in new:
            removed.append(path)

    return {
        "added": added,
        "modified": modified,
        "removed": removed
    }


def save_snapshot(manifest):
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S%fZ"
    )

    snapshot_path = HISTORY_DIR / f"manifest_{timestamp}.json"

    snapshot_path.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8"
    )

    return snapshot_path


def main():
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)

    current = build_manifest()

    previous = None

    if MANIFEST_PATH.exists():
        previous = json.loads(
            MANIFEST_PATH.read_text(encoding="utf-8")
        )

    # Preserve the original manifest before starting history.
    history_files = sorted(HISTORY_DIR.glob("manifest_*.json"))

    if previous is not None:
        if not history_files:
            save_snapshot(previous)
        else:
            latest_history = json.loads(
                history_files[-1].read_text(encoding="utf-8")
            )

            if artifact_map(latest_history) != artifact_map(previous):
                save_snapshot(previous)

    if previous is None:
        changes = {
            "added": sorted(artifact_map(current)),
            "modified": [],
            "removed": []
        }
    else:
        changes = compare_manifests(previous, current)

    total_changes = (
        len(changes["added"])
        + len(changes["modified"])
        + len(changes["removed"])
    )

    # Save a new historical snapshot only when meaningful
    # artifact changes are detected.
    if previous is None or total_changes > 0:
        save_snapshot(current)

        MANIFEST_PATH.write_text(
            json.dumps(current, indent=2),
            encoding="utf-8"
        )

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "change_status": (
            "changes_detected" if total_changes else "no_changes"
        ),
        "added_count": len(changes["added"]),
        "modified_count": len(changes["modified"]),
        "removed_count": len(changes["removed"]),
        "changes": changes
    }

    CHANGE_REPORT_PATH.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("GOVERNANCE VERSIONING")
    print("---------------------")
    print("Current artifacts:", len(current["artifacts"]))
    print("Added:", len(changes["added"]))
    print("Modified:", len(changes["modified"]))
    print("Removed:", len(changes["removed"]))
    print(
        "Historical manifests:",
        len(list(HISTORY_DIR.glob("manifest_*.json")))
    )
    print("Change status:", report["change_status"].upper())


if __name__ == "__main__":
    main()
