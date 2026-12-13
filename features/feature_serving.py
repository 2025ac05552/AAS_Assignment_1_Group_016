import hashlib
import json
import math
import sqlite3
import sys
from pathlib import Path

import duckdb
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.project_io import load_settings

DATABASE_PATH = PROJECT_ROOT / "data" / "warehouse" / "aas_warehouse.duckdb"


def sqlite_type(series):
    if pd.api.types.is_bool_dtype(series.dtype) or pd.api.types.is_integer_dtype(series.dtype):
        return "INTEGER"
    if pd.api.types.is_float_dtype(series.dtype):
        return "REAL"
    return "TEXT"


def normalize_value(value):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value


def canonical_record(record, columns):
    return {column: normalize_value(record[column]) for column in columns}


def record_hash(record, columns):
    canonical = canonical_record(record, columns)
    payload = json.dumps(canonical, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def main():
    settings = load_settings()
    source = duckdb.connect(str(DATABASE_PATH), read_only=True)
    try:
        frame = source.execute(
            "SELECT * FROM offline_employee_features ORDER BY employee_id, case_id"
        ).fetchdf()
    finally:
        source.close()

    target = PROJECT_ROOT / settings["operational_database"]
    target.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(target)

    try:
        connection.execute("DROP TABLE IF EXISTS online_employee_features")
        columns = list(frame.columns)
        definitions = ", ".join(
            '"' + column + '" ' + sqlite_type(frame[column])
            for column in columns
        )
        connection.execute(
            f"CREATE TABLE online_employee_features ({definitions}, "
            "feature_row_hash TEXT NOT NULL, PRIMARY KEY (employee_id, case_id))"
        )

        rows = []
        expected_rows = []
        for record in frame.to_dict("records"):
            canonical = canonical_record(record, columns)
            values = []
            for column in columns:
                value = canonical[column]
                if isinstance(value, (list, dict)):
                    value = json.dumps(value, ensure_ascii=False)
                values.append(value)
            digest = record_hash(record, columns)
            rows.append(tuple(values) + (digest,))
            expected_rows.append((
                str(record["employee_id"]),
                str(record["case_id"]),
                digest
            ))

        placeholders = ",".join("?" for _ in range(len(columns) + 1))
        connection.executemany(
            f"INSERT INTO online_employee_features VALUES ({placeholders})",
            rows
        )
        connection.execute(
            "CREATE TABLE IF NOT EXISTS serving_metadata "
            "(key TEXT PRIMARY KEY, value TEXT)"
        )
        connection.execute(
            "INSERT OR REPLACE INTO serving_metadata VALUES (?, ?)",
            ("feature_version", settings["feature_version"])
        )
        connection.execute(
            "INSERT OR REPLACE INTO serving_metadata VALUES (?, ?)",
            ("source_table", "offline_employee_features")
        )
        connection.commit()

        online_count = connection.execute(
            "SELECT COUNT(*) FROM online_employee_features"
        ).fetchone()[0]
        online_rows = connection.execute(
            "SELECT employee_id, case_id, feature_row_hash "
            "FROM online_employee_features ORDER BY employee_id, case_id"
        ).fetchall()
        expected_rows.sort(key=lambda row: (row[0], row[1]))

        count_parity = online_count == len(frame)
        key_parity = [(r[0], r[1]) for r in online_rows] == [
            (r[0], r[1]) for r in expected_rows
        ]
        value_parity = [r[2] for r in online_rows] == [
            r[2] for r in expected_rows
        ]

        print("ONLINE FEATURE ROWS:", online_count)
        print("OFFLINE/ONLINE ROW COUNT PARITY:", "PASS" if count_parity else "FAIL")
        print("OFFLINE/ONLINE KEY PARITY:", "PASS" if key_parity else "FAIL")
        print("OFFLINE/ONLINE FEATURE HASH PARITY:", "PASS" if value_parity else "FAIL")

        if not (count_parity and key_parity and value_parity):
            raise RuntimeError("Offline/online feature parity check failed.")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
