import sys
from pathlib import Path
import duckdb

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from features.feature_definitions import FEATURE_DEFINITIONS
from features.feature_store import FEATURE_COLUMN_MAPPING

DATABASE_PATH = PROJECT_ROOT / 'data' / 'warehouse' / 'aas_warehouse.duckdb'
REQUIRED = {'employee_id', 'case_id', 'journey_type', 'as_of_date'}
PROHIBITED = {
    'promotion_outcome', 'promotion_decision', 'future_promotion_status',
    'post_training_score', 'post_training_assessment', 'future_performance_rating',
    'poc_final_outcome', 'poc_delivery_result', 'final_project_rating'
}


def run_checks(connection):
    columns = {row[0] for row in connection.execute('DESCRIBE offline_employee_features').fetchall()}
    checks = {}
    checks['required_fields'] = REQUIRED.issubset(columns)
    checks['no_known_future_outcome_columns'] = not bool(columns & PROHIBITED)
    checks['all_features_mapped'] = set(FEATURE_DEFINITIONS) == set(FEATURE_COLUMN_MAPPING)
    checks['mapped_columns_exist'] = all(c in columns for group in FEATURE_COLUMN_MAPPING.values() for c in group)
    bad_dates = connection.execute("SELECT COUNT(*) FROM offline_employee_features WHERE as_of_date IS NULL OR TRY_CAST(as_of_date AS DATE) IS NULL").fetchone()[0]
    checks['valid_as_of_dates'] = bad_dates == 0
    pii_columns = {'email', 'phone', 'national_id', 'aadhaar', 'passport_number', 'pan_number'}
    checks['no_direct_pii_columns'] = not bool({c.lower() for c in columns} & pii_columns)
    future_jds = connection.execute("""SELECT COUNT(*) FROM offline_employee_features f JOIN employee_role_journey_cases c ON f.case_id=c.case_id JOIN employee_role_job_descriptions jd ON c.target_jd_id=jd.jd_id WHERE TRY_CAST(jd.effective_date AS DATE) > TRY_CAST(f.as_of_date AS DATE)""").fetchone()[0]
    checks['job_description_point_in_time_valid'] = future_jds == 0
    # Availability is a planning constraint, not an employee performance feature.
    checks['capacity_not_used_as_competency'] = not any(
        'weekly_available_hours' in group or 'scheduled_working_hours' in group
        for name, group in FEATURE_COLUMN_MAPPING.items()
        if name in {'onboarding_competency_gap', 'promotion_readiness_gap', 'appraisal_performance_trend'}
    )
    # Confirm all pending expectation records are excluded from authoritative deltas.
    if {'responsibility_review_status', 'responsibility_delta_count'}.issubset(columns):
        pending = connection.execute("SELECT COUNT(*) FROM offline_employee_features WHERE lower(responsibility_review_status) LIKE '%pending%' AND responsibility_delta_count <> 0").fetchone()[0]
        checks['pending_expectations_not_authoritative'] = pending == 0
    else:
        checks['pending_expectations_not_authoritative'] = False
    return checks


def main():
    connection = duckdb.connect(str(DATABASE_PATH), read_only=True)
    try:
        checks = run_checks(connection)
        print('\nFEATURE QUALITY, LEAKAGE AND FAIRNESS CHECKS')
        for name, passed in checks.items():
            print(f"{'PASS' if passed else 'FAIL'}: {name}")
        print('\nOVERALL STATUS:', 'SUCCESS' if all(checks.values()) else 'FAILED')
        if not all(checks.values()):
            raise SystemExit(1)
    finally:
        connection.close()


if __name__ == '__main__':
    main()
