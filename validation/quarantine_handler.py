import json
from pathlib import Path
from datetime import datetime, timezone

from validation.privacy_checks import mask_sensitive_data


PROJECT_ROOT = Path(__file__).resolve().parent.parent
QUARANTINE_DIRECTORY = PROJECT_ROOT / "data" / "quarantine"
QUARANTINE_FILE = QUARANTINE_DIRECTORY / "quarantined_records.json"


def _get_record_id(record):
    if not isinstance(record, dict):
        return "UNKNOWN"

    return (
        record.get("record_id")
        or record.get("employee_id")
        or record.get("jd_id")
        or record.get("matrix_id")
        or record.get("competency_id")
        or "UNKNOWN"
    )


def quarantine_records(records, source_file, category, rejection_reasons):
    """Store rejected records with metadata and masked sensitive content."""
    QUARANTINE_DIRECTORY.mkdir(parents=True, exist_ok=True)

    if QUARANTINE_FILE.exists():
        with open(QUARANTINE_FILE, "r", encoding="utf-8-sig") as file:
            quarantined_data = json.load(file)
    else:
        quarantined_data = []

    # Sanitize previously stored entries as well, including older raw copies.
    for item in quarantined_data:
        if isinstance(item, dict) and "original_record" in item:
            item["original_record"] = mask_sensitive_data(
                item["original_record"]
            )

    existing_keys = {
        (item.get("record_id"), item.get("source_file"))
        for item in quarantined_data
        if isinstance(item, dict)
    }

    added_count = 0

    for record in records:
        record_id = _get_record_id(record)
        unique_key = (record_id, source_file)

        if unique_key in existing_keys:
            continue

        quarantine_entry = {
            "record_id": record_id,
            "source_file": source_file,
            "category": category,
            "rejection_reasons": rejection_reasons,
            "quarantine_timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "original_record": mask_sensitive_data(record)
        }

        quarantined_data.append(quarantine_entry)
        existing_keys.add(unique_key)
        added_count += 1

    with open(QUARANTINE_FILE, "w", encoding="utf-8-sig") as file:
        json.dump(quarantined_data, file, indent=4, ensure_ascii=False)

    return added_count
