import argparse
import sys
from pathlib import Path
from datetime import date, datetime, timedelta
import json
import hashlib
from datetime import datetime, timezone

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from utils.project_io import read_json, write_json, load_settings
DB = PROJECT_ROOT / 'data' / 'warehouse' / 'aas_warehouse.duckdb'


def monday_of(value):
    return value - timedelta(days=value.weekday())


def weekly_capacity(employee_id, week_start, schedules, leaves, events, include_disruptions=True, availability_from=None):
    candidates = [s for s in schedules if s['employee_id'] == employee_id and date.fromisoformat(s['effective_from']) <= week_start + timedelta(days=6)]
    if not candidates:
        return 0.0, {'base_hours': 0.0, 'leave_reduction': 0.0, 'event_adjustment': 0.0}
    schedule = sorted(candidates, key=lambda x: x['effective_from'])[-1]
    base = float(schedule.get('available_learning_hours_per_week', 0))
    days = schedule.get('working_days', [])
    effective_from = date.fromisoformat(schedule['effective_from'])
    active_from = max(week_start, effective_from, availability_from or week_start)
    week_end = week_start + timedelta(days=6)
    active_workdays = sum(1 for offset in range(7) if active_from <= week_start + timedelta(days=offset) <= week_end and (week_start + timedelta(days=offset)).strftime('%A') in days)
    base = base * active_workdays / len(days) if days else 0.0
    leave_reduction = 0.0
    event_adjustment = 0.0
    if include_disruptions:
        for leave in leaves:
            if leave.get('employee_id') != employee_id or str(leave.get('approval_status','')).lower() != 'approved':
                continue
            start, end = date.fromisoformat(leave['start_date']), date.fromisoformat(leave['end_date'])
            for offset in range(7):
                day = week_start + timedelta(days=offset)
                if start <= day <= end and active_from <= day <= week_end and day.strftime('%A') in days and days:
                    leave_reduction += float(schedule.get('available_learning_hours_per_week', 0)) / len(days)
        for event in events:
            if event.get('employee_id') != employee_id:
                continue
            start, end = date.fromisoformat(event['start_date']), date.fromisoformat(event['end_date'])
            if start <= week_end and end >= active_from:
                event_adjustment += float(event.get('learning_capacity_change_hours', 0))
    available = max(0.0, base - leave_reduction + event_adjustment)
    return round(available, 2), {'base_hours': base, 'leave_reduction': round(leave_reduction,2), 'event_adjustment': round(event_adjustment,2)}


def build_schedule(plans, schedules, leaves, events, start_date, include_disruptions=True, max_weeks=26):
    results = []
    for plan in plans:
        employee_id = plan['employee_id']
        pending_modules = [dict(m, remaining_hours=float(m['duration_hours'])) for m in plan['modules']]
        current_week = monday_of(start_date)
        for week_index in range(max_weeks):
            if not pending_modules:
                break
            capacity, components = weekly_capacity(employee_id, current_week, schedules, leaves, events, include_disruptions, start_date)
            budget = capacity
            allocations = []
            while budget > 1e-9 and pending_modules:
                module = pending_modules[0]
                allocation = min(budget, module['remaining_hours'])
                allocations.append({'module_id': module['module_id'], 'module_name': module['module_name'], 'hours': round(allocation,2), 'module_complete_this_week': allocation >= module['remaining_hours'] - 1e-9})
                module['remaining_hours'] = round(module['remaining_hours'] - allocation, 6)
                budget = round(budget - allocation, 6)
                if module['remaining_hours'] <= 1e-6:
                    pending_modules.pop(0)
            if allocations or components['base_hours'] > 0:
                results.append({'employee_id': employee_id, 'case_id': plan['case_id'], 'plan_id': plan['plan_id'], 'week_start': current_week.isoformat(), 'week_end': (current_week+timedelta(days=6)).isoformat(), 'capacity_hours': capacity, 'capacity_components': components, 'scheduled_hours': round(sum(a['hours'] for a in allocations),2), 'allocations': allocations, 'unscheduled_module_ids': [m['module_id'] for m in pending_modules]})
            current_week += timedelta(days=7)
        if pending_modules:
            results.append({'employee_id': employee_id, 'case_id': plan['case_id'], 'plan_id': plan['plan_id'], 'week_start': current_week.isoformat(), 'week_end': None, 'capacity_hours': 0, 'scheduled_hours': 0, 'allocations': [], 'unscheduled_module_ids': [m['module_id'] for m in pending_modules], 'warning': 'Schedule horizon reached before all modules could be allocated.'})
    return results


def main():
    import duckdb
    parser = argparse.ArgumentParser()
    parser.add_argument('--as-of-date', default=None)
    args = parser.parse_args()
    settings = load_settings()
    start_date = date.fromisoformat(args.as_of_date or settings['as_of_date'])
    input_paths = [
        PROJECT_ROOT/'data/operational_store/learning_plans.json',
        PROJECT_ROOT/'data/silver/workforce/employee_schedules.json',
        PROJECT_ROOT/'data/silver/workforce/leave_records.json',
        PROJECT_ROOT/'data/silver/workforce/workload_events.json'
    ]
    fingerprints = {}
    for path in input_paths:
        fingerprints[str(path.relative_to(PROJECT_ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
   
    
    state_path = PROJECT_ROOT / 'scheduling' / 'input_state.json'
    previous = json.loads(state_path.read_text(encoding='utf-8')) if state_path.exists() else {}

    # Include the scheduling as-of date as an input dependency.
    as_of_hash = hashlib.sha256(start_date.isoformat().encode('utf-8')).hexdigest()
    fingerprints['__as_of_date__'] = as_of_hash

    # Backward compatibility with existing fingerprint files.
    if '__as_of_date__' not in previous:
        previous['__as_of_date__'] = as_of_hash

    changed_inputs = [
        name for name, digest in fingerprints.items()
        if previous.get(name) != digest
    ]

    # Load existing schedule history.
    history_path = PROJECT_ROOT / 'scheduling' / 'schedule_history.json'
    history = json.loads(history_path.read_text(encoding='utf-8')) if history_path.exists() else []

    # Do not create another version when inputs are unchanged
    # and the latest version already has a preserved snapshot.
    if not changed_inputs and history:
        latest = history[-1]
        snapshot_directory = latest.get('snapshot_directory')

        if snapshot_directory and (PROJECT_ROOT / snapshot_directory).is_dir():
            print('NO SCHEDULING INPUT CHANGES DETECTED.')
            print('REUSING SCHEDULE VERSION:', latest['schedule_version'])
            print('SNAPSHOT DIRECTORY:', snapshot_directory)
            print('SCHEDULE ROWS:', latest['schedule_rows'])
            print('SCHEDULE STATUS: UNCHANGED - NO NEW VERSION CREATED')
            return

    plans = read_json('data/operational_store/learning_plans.json')
    schedules = read_json('data/silver/workforce/employee_schedules.json')
    leaves = read_json('data/silver/workforce/leave_records.json')
    events = read_json('data/silver/workforce/workload_events.json')
    actual = build_schedule(plans, schedules, leaves, events, start_date, True, settings['max_schedule_weeks'])
    baseline = build_schedule(plans, schedules, leaves, events, start_date, False, settings['max_schedule_weeks'])
    write_json('data/operational_store/training_schedule.json', actual)
    write_json('data/operational_store/training_schedule_baseline.json', baseline)
    summaries = []
    for plan in plans:
        plan_rows = [row for row in actual if row.get('plan_id') == plan['plan_id'] and row.get('allocations')]
        final_row = plan_rows[-1] if plan_rows else None
        estimated_finish = final_row.get('week_end') if final_row else None
        deadline = plan.get('required_by') or plan.get('target_completion_date')
        pending_ids = final_row.get('unscheduled_module_ids', []) if final_row else [m['module_id'] for m in plan.get('modules', [])]
        if pending_ids:
            status = 'not_scheduled_within_horizon'
        elif not plan.get('modules'):
            status = 'no_training_modules_required'
        elif deadline and estimated_finish:
            status = 'on_track' if date.fromisoformat(estimated_finish) <= date.fromisoformat(deadline) else 'at_risk'
        else:
            status = 'scheduled_deadline_not_available'
        summaries.append({'plan_id':plan['plan_id'],'employee_id':plan['employee_id'],'case_id':plan['case_id'],'journey_type':plan['journey_type'],'estimated_completion_date':estimated_finish,'target_deadline':deadline,'completion_status':status,'total_learning_hours':plan.get('total_learning_hours',0),'uncovered_skills':plan.get('uncovered_skills',[])})
    write_json('data/operational_store/training_schedule_summary.json', summaries)
    actual_map = {(x['case_id'], x['week_start']): x for x in actual}
    base_map = {(x['case_id'], x['week_start']): x for x in baseline}
    plans_by_case = {plan['case_id']: plan for plan in plans}
    diffs = []
    for key in sorted(set(actual_map) | set(base_map)):
        actual_row = actual_map.get(key, {})
        baseline_row = base_map.get(key, {})
        plan = plans_by_case[key[0]]
        week_start = date.fromisoformat(key[1])

        # A missing schedule row can mean that the baseline plan had already
        # finished, not that the employee had zero learning capacity. Recompute
        # capacity independently so timeline comparisons remain meaningful.
        actual_capacity = actual_row.get('capacity_hours')
        if actual_capacity is None:
            actual_capacity, _ = weekly_capacity(
                plan['employee_id'], week_start, schedules, leaves, events, True, start_date
            )
        baseline_capacity = baseline_row.get('capacity_hours')
        if baseline_capacity is None:
            baseline_capacity, _ = weekly_capacity(
                plan['employee_id'], week_start, schedules, leaves, events, False, start_date
            )

        actual_allocations = actual_row.get('allocations', [])
        baseline_allocations = baseline_row.get('allocations', [])
        capacity_changed = actual_capacity != baseline_capacity
        allocations_changed = actual_allocations != baseline_allocations
        if capacity_changed or allocations_changed:
            if capacity_changed and allocations_changed:
                reason = 'Weekly capacity changed and training allocations were consequently adjusted.'
            elif capacity_changed:
                reason = 'Weekly learning capacity changed because approved leave and/or a dated workload event affected this week.'
            else:
                reason = "Training allocations shifted because an earlier disruption changed unfinished-module carry-over; this week’s capacity was unchanged."
            diffs.append({
                'case_id': key[0],
                'week_start': key[1],
                'baseline_capacity_hours': baseline_capacity,
                'updated_capacity_hours': actual_capacity,
                'capacity_changed': capacity_changed,
                'allocations_changed': allocations_changed,
                'baseline_allocations': baseline_allocations,
                'updated_allocations': actual_allocations,
                'reason': reason
            })
    run_version = datetime.now(timezone.utc).strftime('SCHED-%Y%m%dT%H%M%S%fZ')
    diff_doc={'schedule_version':run_version,'configured_version':settings['schedule_version'],'as_of_date':start_date.isoformat(),'changed_inputs':changed_inputs,'changes':diffs}
    write_json('data/operational_store/schedule_timeline_diff.json',diff_doc)

    # Preserve an immutable snapshot for every successful schedule run.
    snapshot_dir = PROJECT_ROOT/'data'/'operational_store'/'schedule_versions'/run_version
    snapshot_dir.mkdir(parents=True, exist_ok=False)
    snapshot_sources = {
        'training_schedule.json': PROJECT_ROOT/'data/operational_store/training_schedule.json',
        'training_schedule_baseline.json': PROJECT_ROOT/'data/operational_store/training_schedule_baseline.json',
        'training_schedule_summary.json': PROJECT_ROOT/'data/operational_store/training_schedule_summary.json',
        'schedule_timeline_diff.json': PROJECT_ROOT/'data/operational_store/schedule_timeline_diff.json'
    }
    snapshot_hashes = {}
    for filename, source_path in snapshot_sources.items():
        destination = snapshot_dir/filename
        destination.write_bytes(source_path.read_bytes())
        snapshot_hashes[filename] = hashlib.sha256(destination.read_bytes()).hexdigest()
    (snapshot_dir/'input_fingerprints.json').write_text(json.dumps(fingerprints, indent=2), encoding='utf-8')
    snapshot_hashes['input_fingerprints.json'] = hashlib.sha256((snapshot_dir/'input_fingerprints.json').read_bytes()).hexdigest()

    conn=duckdb.connect(str(DB))
    try:
        conn.execute('CREATE OR REPLACE TABLE training_schedule AS SELECT * FROM read_json_auto(?)',[str(PROJECT_ROOT/'data/operational_store/training_schedule.json')]) if actual else conn.execute('CREATE OR REPLACE TABLE training_schedule (employee_id VARCHAR, case_id VARCHAR, week_start DATE)')
        conn.execute('CREATE OR REPLACE TABLE training_schedule_summary AS SELECT * FROM read_json_auto(?)',[str(PROJECT_ROOT/'data/operational_store/training_schedule_summary.json')]) if summaries else conn.execute('CREATE OR REPLACE TABLE training_schedule_summary (plan_id VARCHAR, employee_id VARCHAR, case_id VARCHAR, completion_status VARCHAR)')
        conn.execute('CREATE OR REPLACE TABLE schedule_timeline_diff AS SELECT * FROM read_json_auto(?)',[str(PROJECT_ROOT/'data/operational_store/schedule_timeline_diff.json')]) if diffs else conn.execute('CREATE OR REPLACE TABLE schedule_timeline_diff (schedule_version VARCHAR, as_of_date DATE, changes JSON)')
    finally: conn.close()

    # Commit input fingerprints only after schedule files and the warehouse table are updated.
    state_path.write_text(json.dumps(fingerprints, indent=2), encoding='utf-8')
    history.append({
        'schedule_version': run_version,
        'created_at': datetime.now(timezone.utc).isoformat(),
        'changed_inputs': changed_inputs,
        'changed_week_count': len(diffs),
        'schedule_rows': len(actual),
        'snapshot_directory': str(snapshot_dir.relative_to(PROJECT_ROOT)),
        'snapshot_sha256': snapshot_hashes
    })
    history_path.write_text(json.dumps(history, indent=2), encoding='utf-8')
    print('SCHEDULE VERSION:', run_version)
    print('SNAPSHOT DIRECTORY:', snapshot_dir.relative_to(PROJECT_ROOT))
    print('SCHEDULE ROWS:',len(actual))
    print('SCHEDULE SUMMARIES:',len(summaries))
    print('DISRUPTION-RELATED WEEKLY CHANGES:',len(diffs))
    print('INPUT CHANGES DETECTED:', len(changed_inputs))
    print('SCHEDULE STATUS: SUCCESS')

if __name__=='__main__': main()
