import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from utils.project_io import read_json, write_json, load_settings

DB = PROJECT_ROOT / 'data' / 'warehouse' / 'aas_warehouse.duckdb'

def norm(value):
    """Normalize only casing and surrounding whitespace, not skill meaning."""
    return str(value).strip().casefold()


def ordered_modules(required_skills, catalogue):
    """Select modules that explicitly teach required skills, then add prerequisites.

    Prerequisite modules are included in the plan but are never treated as
    coverage for the skill that caused the dependent module to be selected.
    """
    required_by_key = {}
    for skill in required_skills:
        display = str(skill).strip()
        if display:
            required_by_key.setdefault(norm(display), display)

    selected = []
    uncovered = []
    for skill_key, display_skill in sorted(required_by_key.items()):
        matches = [
            module for module in catalogue
            if any(norm(module_skill) == skill_key for module_skill in module.get('skills', []))
        ]
        if not matches:
            uncovered.append(display_skill)
            continue
        for module in matches:
            if module['module_id'] not in {item['module_id'] for item in selected}:
                selected.append(module)

    by_id = {module['module_id']: module for module in catalogue}
    needed = {module['module_id'] for module in selected}

    def add_prerequisites(module_id):
        for prerequisite in by_id[module_id].get('prerequisites', []):
            if prerequisite not in by_id:
                raise ValueError(f"Unknown prerequisite {prerequisite} for {module_id}")
            if prerequisite not in needed:
                needed.add(prerequisite)
                add_prerequisites(prerequisite)

    for module_id in list(needed):
        add_prerequisites(module_id)

    ordered, temporary, permanent = [], set(), set()

    def visit(module_id):
        if module_id in permanent:
            return
        if module_id in temporary:
            raise ValueError('Cycle detected in learning module prerequisites')
        temporary.add(module_id)
        for prerequisite in by_id[module_id].get('prerequisites', []):
            if prerequisite in needed:
                visit(prerequisite)
        temporary.remove(module_id)
        permanent.add(module_id)
        ordered.append(by_id[module_id])

    for module_id in sorted(needed):
        visit(module_id)

    return ordered, sorted(uncovered, key=str.casefold)


def main():
    import duckdb
    settings = load_settings()
    catalogue = read_json('data/silver/learning/learning_catalogue.json')
    connection = duckdb.connect(str(DB), read_only=True)
    try:
        cases = connection.execute('SELECT * FROM employee_role_journey_cases order by case_id').fetchdf().to_dict('records')
        features = connection.execute('SELECT * FROM offline_employee_features').fetchdf().to_dict('records')
        matrices = connection.execute('SELECT * FROM employee_role_competency_matrices').fetchdf().to_dict('records')
        work_requirements = connection.execute('SELECT * FROM projects_work_stack_requirements').fetchdf().to_dict('records')
    finally:
        connection.close()

    feature_by_case = {r['case_id']: r for r in features}
    matrix_by_emp = {r['employee_id']: r for r in matrices}
    requirement_by_emp = {r['employee_id']: r for r in work_requirements}
    plans = []
    for case in cases:
        f = feature_by_case.get(case['case_id'], {})
        journey = case['journey_type']
        if journey == 'onboarding':
            skills = set(json.loads(f.get('onboarding_competency_gaps') or '[]'))
            skills.update(json.loads(f.get('resume_missing_skills') or '[]'))
        elif journey == 'promotion':
            skills = set(json.loads(f.get('promotion_competency_gaps') or '[]'))
            skills.update(json.loads(f.get('promotion_not_assessed') or '[]'))
        else:
            skills = set(json.loads(f.get('work_stack_missing_skills') or '[]'))

        skills_by_key = {}

        # Sort before deduplication so capitalization selection is deterministic.
        for skill in sorted(skills, key=lambda x: (norm(x), str(x))):
            display_skill = str(skill).strip()

            if display_skill:
                skills_by_key.setdefault(norm(display_skill), display_skill)

        skills = set(skills_by_key.values())

        skills = set(skills_by_key.values())
        modules, uncovered = ordered_modules(skills, catalogue)
        total_hours = round(sum(float(m['duration_hours']) for m in modules), 2)
        plan = {
            'plan_id': f"PLAN-{case['case_id']}", 'plan_version': settings['plan_version'],
            'employee_id': case['employee_id'], 'case_id': case['case_id'],
            'journey_type': journey, 'target_role': case.get('target_role'),
            'target_completion_date': case.get('target_completion_date'),
            'as_of_date': settings['as_of_date'], 'identified_skill_gaps': sorted(skills, key=lambda x: (x.casefold(), x)),
            'uncovered_skills': uncovered, 'total_learning_hours': total_hours,
            'status': 'draft_pending_human_review',
            'modules': [
                {'sequence': i+1, 'module_id': m['module_id'], 'module_name': m['module_name'],
                 'skills': m['skills'], 'duration_hours': m['duration_hours'],
                 'prerequisites': m.get('prerequisites', []), 'delivery_mode': m.get('delivery_mode')}
                for i, m in enumerate(modules)
            ]
        }
        if journey == 'work_stack':
            req = requirement_by_emp.get(case['employee_id'], {})
            plan['business_priority'] = req.get('priority')
            plan['required_by'] = req.get('required_by')
            plan['requirement_approval_status'] = req.get('approval_status')
            plan['recommendation_status'] = 'provisional_pending_manager_or_sme_confirmation' if 'pending' in str(req.get('approval_status', '')).lower() else 'draft_pending_human_review'
        plans.append(plan)

    write_json('data/operational_store/learning_plans.json', plans)
    conn = duckdb.connect(str(DB))
    try:
        conn.execute('CREATE OR REPLACE TABLE learning_plans AS SELECT * FROM read_json_auto(?)', [str(PROJECT_ROOT/'data/operational_store/learning_plans.json')])
    finally:
        conn.close()
    print('LEARNING PLANS GENERATED:', len(plans))
    print('Modules assigned:', sum(len(p['modules']) for p in plans))
    print('Unmapped skill instances:', sum(len(p['uncovered_skills']) for p in plans))

if __name__ == '__main__':
    main()
