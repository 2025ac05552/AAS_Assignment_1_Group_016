
import json
import shutil
from pathlib import Path
from datetime import datetime, timezone


PROJECT_ROOT = Path(__file__).resolve().parent.parent

MANIFEST_PATH = (
    PROJECT_ROOT / "data" / "bronze" / "ingestion_manifest.json"
)


def ingest_to_bronze(category):

    source_dir = PROJECT_ROOT / "data" / "source_data" / category
    bronze_dir = PROJECT_ROOT / "data" / "bronze" / category

    bronze_dir.mkdir(parents=True, exist_ok=True)

    if MANIFEST_PATH.exists():
        with open(MANIFEST_PATH, "r", encoding="utf-8-sig") as file:
            manifest = json.load(file)
    else:
        manifest = []

    if not isinstance(manifest, list):
        raise ValueError("Ingestion manifest must contain a JSON list.")

    ingested_files = []

    for source_file in sorted(source_dir.glob("*.json")):

        with open(source_file, "r", encoding="utf-8-sig") as file:
            records = json.load(file)

        if not isinstance(records, list):
            print(f"Skipped {source_file.name}: Expected a JSON list.")
            continue

        bronze_file = bronze_dir / source_file.name

        # Preserve the original source file in Bronze
        shutil.copy2(source_file, bronze_file)

        entry = {
            "source_layer": "source_data",
            "target_layer": "bronze",
            "category": category,
            "file_name": source_file.name,
            "source_path": str(source_file.relative_to(PROJECT_ROOT)),
            "bronze_path": str(bronze_file.relative_to(PROJECT_ROOT)),
            "record_count": len(records),
            "ingestion_timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "SUCCESS"
        }

        # Update the existing entry instead of duplicating it
        manifest = [
            item for item in manifest
            if not (
                item.get("category") == category
                and item.get("file_name") == source_file.name
            )
        ]

        manifest.append(entry)
        ingested_files.append(entry)

        print(
            f"Bronze ingestion: {source_file.name} "
            f"({len(records)} records)"
        )

    with open(MANIFEST_PATH, "w", encoding="utf-8-sig") as file:
        json.dump(manifest, file, indent=4)

    print(f"\nCategory: {category}")
    print(f"Files moved to Bronze: {len(ingested_files)}")
