import sys
from pathlib import Path
import duckdb

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from utils.project_io import read_json, write_json
DB = PROJECT_ROOT / 'data' / 'warehouse' / 'aas_warehouse.duckdb'


def main():
    plans = read_json('data/operational_store/learning_plans.json')
    rubrics = read_json('data/silver/learning/evaluation_rubrics.json')
    rubric_by_module = {r['module_id']: r for r in rubrics}
    evaluations = []
    for plan in plans:
        for module in plan['modules']:
            rubric = rubric_by_module.get(module['module_id'])
            if not rubric:
                evaluations.append({'evaluation_id': f"EVAL-{plan['case_id']}-{module['module_id']}", 'employee_id': plan['employee_id'], 'case_id': plan['case_id'], 'module_id': module['module_id'], 'status': 'rubric_missing_manual_setup_required', 'human_review_required': True})
                continue
            evaluations.append({
                'evaluation_id': f"EVAL-{plan['case_id']}-{module['module_id']}",
                'employee_id': plan['employee_id'], 'case_id': plan['case_id'],
                'journey_type': plan['journey_type'], 'module_id': module['module_id'],
                'rubric_id': rubric['rubric_id'], 'rubric_version': rubric.get('version', 'unversioned'),
                'assessment_type': rubric['assessment_type'], 'criteria': rubric['criteria'],
                'pass_threshold': rubric['pass_threshold'], 'reviewer_role': rubric['reviewer_role'],
                'hands_on_evidence_required': True,
                'evidence_example': 'Submit the practical task/demo artefact and supporting notes.',
                'score': None, 'reviewer_id': None, 'reviewer_decision': 'pending_human_review',
                'status': 'not_started', 'human_review_required': True
            })
    write_json('data/operational_store/evaluation_queue.json', evaluations)
    conn = duckdb.connect(str(DB))
    try:
        conn.execute('CREATE OR REPLACE TABLE evaluation_queue AS SELECT * FROM read_json_auto(?)', [str(PROJECT_ROOT/'data/operational_store/evaluation_queue.json')]) if evaluations else conn.execute('CREATE OR REPLACE TABLE evaluation_queue (evaluation_id VARCHAR, employee_id VARCHAR, case_id VARCHAR, module_id VARCHAR, status VARCHAR)')
    finally:
        conn.close()
    print('EVALUATION TEMPLATES CREATED:', len(evaluations))
    print('All evaluations require a human reviewer; no scores or approvals were fabricated.')

if __name__ == '__main__':
    main()
