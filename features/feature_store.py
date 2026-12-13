import json
import sys
from pathlib import Path
import duckdb

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from features.feature_definitions import FEATURE_DEFINITIONS
from utils.project_io import load_settings

DATABASE_PATH = PROJECT_ROOT / 'data' / 'warehouse' / 'aas_warehouse.duckdb'
FEATURE_VERSION = load_settings()['feature_version']

FEATURE_COLUMN_MAPPING = {
    'resume_role_fit': ['resume_role_fit_pct', 'resume_matched_skills', 'resume_missing_skills'],
    'onboarding_competency_gap': ['onboarding_competency_gaps'],
    'interview_strengths_gaps': ['interview_feedback_status'],
    'responsibility_delta': ['responsibility_delta_count', 'responsibility_proposed_delta_count', 'responsibility_review_status'],
    'promotion_readiness_gap': ['promotion_competency_gaps', 'promotion_not_assessed'],
    'appraisal_performance_trend': ['appraisal_average_rating', 'appraisal_review_count', 'appraisal_trend_status'],
    'feedback_360_summary': ['feedback_360_average_rating', 'feedback_360_strengths', 'feedback_360_development_areas'],
    'work_stack_skill_gap': ['work_stack_missing_skills'],
    'poc_delivery_urgency': ['work_stack_priority', 'days_until_required_by', 'poc_deadline', 'project_delivery_status', 'days_until_delivery_milestone', 'poc_urgency_priority_weight', 'poc_urgency_deadline_weight', 'poc_delivery_urgency_score'],
    'weekly_available_hours': ['weekly_available_hours'],
    'weekly_workload': ['scheduled_working_hours', 'workload_capacity_adjustment_hours']
}


def register_features(connection):
    connection.execute('''CREATE TABLE IF NOT EXISTS feature_registry (
        feature_name VARCHAR PRIMARY KEY, description VARCHAR, journey VARCHAR,
        source VARCHAR, category VARCHAR, leakage_risk VARCHAR, version VARCHAR,
        registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    for name, details in FEATURE_DEFINITIONS.items():
        connection.execute('''INSERT OR REPLACE INTO feature_registry
            (feature_name, description, journey, source, category, leakage_risk, version, registered_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)''', [
            name, details['description'], details['journey'], json.dumps(details['source']),
            details['category'], details['leakage_risk'], FEATURE_VERSION])


def verify_mapping(connection):
    exists = connection.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_name='offline_employee_features'").fetchone()[0]
    if not exists:
        raise RuntimeError('offline_employee_features is missing; run feature_engineering.py first.')
    columns = {row[0] for row in connection.execute('DESCRIBE offline_employee_features').fetchall()}
    missing = {name: [c for c in mapped if c not in columns] for name, mapped in FEATURE_COLUMN_MAPPING.items()}
    missing = {name: cols for name, cols in missing.items() if cols}
    unmapped = set(FEATURE_DEFINITIONS) - set(FEATURE_COLUMN_MAPPING)
    extra = set(FEATURE_COLUMN_MAPPING) - set(FEATURE_DEFINITIONS)
    if missing or unmapped or extra:
        raise RuntimeError(f'Feature mapping invalid. Missing columns={missing}; unmapped={unmapped}; extra={extra}')
    return columns


def main():
    connection = duckdb.connect(str(DATABASE_PATH))
    try:
        register_features(connection)
        columns = verify_mapping(connection)
        print('FEATURE STORE STATUS: SUCCESS')
        print('Registered features:', len(FEATURE_DEFINITIONS))
        print('Mapped features:', len(FEATURE_COLUMN_MAPPING))
        print('Offline feature columns:', len(columns))
    finally:
        connection.close()


if __name__ == '__main__':
    main()
