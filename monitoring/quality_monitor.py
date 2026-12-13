import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import duckdb

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

DATABASE_PATH = PROJECT_ROOT / 'data' / 'warehouse' / 'aas_warehouse.duckdb'
BASELINE_PATH = PROJECT_ROOT / 'monitoring' / 'drift_baseline.json'
REPORT_PATH = PROJECT_ROOT / 'monitoring' / 'drift_report.json'
NUMERIC_FEATURES = [
    'resume_role_fit_pct',
    'appraisal_average_rating',
    'feedback_360_average_rating',
    'weekly_available_hours',
    'scheduled_working_hours',
    'poc_delivery_urgency_score'
]


def build_profile(frame):
    profile = {'row_count': int(len(frame)), 'features': {}}
    for name in NUMERIC_FEATURES:
        if name not in frame.columns:
            continue
        values = frame[name].dropna()
        profile['features'][name] = {
            'non_null_count': int(values.count()),
            'null_rate': round(float(frame[name].isna().mean()), 4),
            'mean': round(float(values.mean()), 4) if len(values) else None,
            'std': round(float(values.std(ddof=0)), 4) if len(values) else None,
            'minimum': round(float(values.min()), 4) if len(values) else None,
            'maximum': round(float(values.max()), 4) if len(values) else None
        }
    return profile


def compare_profiles(baseline, current, relative_mean_threshold=0.25, null_rate_threshold=0.20):
    comparisons = []
    alerts = []
    for name, current_stats in current['features'].items():
        old = baseline.get('features', {}).get(name)
        if not old:
            comparisons.append({'feature': name, 'status': 'new_feature_no_baseline'})
            continue
        mean_change = None
        if old.get('mean') is not None and current_stats.get('mean') is not None:
            denominator = max(abs(old['mean']), 1.0)
            mean_change = abs(current_stats['mean'] - old['mean']) / denominator
        null_change = abs(current_stats['null_rate'] - old.get('null_rate', 0.0))
        triggered = (mean_change is not None and mean_change > relative_mean_threshold) or null_change > null_rate_threshold
        item = {
            'feature': name,
            'baseline_mean': old.get('mean'),
            'current_mean': current_stats.get('mean'),
            'relative_mean_change': round(mean_change, 4) if mean_change is not None else None,
            'baseline_null_rate': old.get('null_rate'),
            'current_null_rate': current_stats.get('null_rate'),
            'status': 'drift_alert' if triggered else 'within_threshold'
        }
        comparisons.append(item)
        if triggered:
            alerts.append(name)
    return comparisons, alerts


def main():
    connection = duckdb.connect(str(DATABASE_PATH), read_only=True)
    try:
        frame = connection.execute('SELECT * FROM offline_employee_features').fetchdf()
    finally:
        connection.close()

    checks = {
        'feature_rows_present': len(frame) > 0,
        'no_null_employee_ids': frame['employee_id'].notna().all(),
        'capacity_nonnegative': frame['weekly_available_hours'].notna().all() and (frame['weekly_available_hours'] >= 0).all(),
        'journey_values_valid': set(frame['journey_type'].dropna()).issubset({'onboarding', 'promotion', 'work_stack'})
    }
    print('FEATURE QUALITY MONITORING')
    for name, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'}: {name}")
    if not all(checks.values()):
        raise SystemExit('Feature quality monitoring failed.')

    current = build_profile(frame)
    if BASELINE_PATH.exists():
        baseline = json.loads(BASELINE_PATH.read_text(encoding='utf-8'))
        comparisons, alerts = compare_profiles(baseline, current)
        drift_status = 'alert' if alerts else 'within_threshold'
    else:
        BASELINE_PATH.write_text(json.dumps(current, indent=2), encoding='utf-8')
        comparisons, alerts = [], []
        drift_status = 'baseline_initialized'

    report = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'row_count': current['row_count'],
        'drift_status': drift_status,
        'alerts': alerts,
        'comparisons': comparisons,
        'limitations': 'Small synthetic sample; thresholds are operational indicators, not statistical drift proof.'
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('DRIFT MONITOR STATUS:', drift_status.upper())
    print('DRIFT ALERT FEATURES:', alerts)


if __name__ == '__main__':
    main()
