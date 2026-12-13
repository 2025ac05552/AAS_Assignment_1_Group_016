import subprocess, sys, json
from pathlib import Path
from datetime import datetime, timezone
PROJECT_ROOT=Path(__file__).resolve().parents[1]
STAGES=[
 ('feature_engineering','features/feature_engineering.py'),
 ('feature_registry','features/feature_store.py'),
 ('feature_quality','features/feature_quality_checks.py'),
 ('learning_plans','planning/plan_generator.py'),
 ('evaluation_queue','planning/evaluation_workflow.py'),
 ('dynamic_scheduling','scheduling/schedule_generator.py'),
 ('online_feature_serving','features/feature_serving.py'),
 ('document_index','ingestion/document_ingestion.py'),
 ('monitoring','monitoring/quality_monitor.py'),
 ('governance_versioning','governance/versioning.py')
]

def main():
    log={'run_id':datetime.now(timezone.utc).strftime('RUN-%Y%m%dT%H%M%SZ'),'started_at':datetime.now(timezone.utc).isoformat(),'stages':[],'status':'running'}
    for name,script in STAGES:
        print(f'\n=== PIPELINE STAGE: {name} ===',flush=True)
        result=subprocess.run([sys.executable,str(PROJECT_ROOT/script)],cwd=PROJECT_ROOT,text=True,capture_output=True)
        entry={'stage':name,'script':script,'return_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr,'status':'success' if result.returncode==0 else 'failed'}
        log['stages'].append(entry)
        print(result.stdout)
        if result.stderr: print(result.stderr,file=sys.stderr)
        if result.returncode!=0:
            log['status']='failed'; break
    else: log['status']='success'
    log['finished_at']=datetime.now(timezone.utc).isoformat()
    log_path=PROJECT_ROOT/'orchestration'/'run_logs.json'
    existing=[]
    if log_path.exists():
        try: existing=json.loads(log_path.read_text(encoding='utf-8'))
        except Exception: existing=[]
    existing.append(log); log_path.write_text(json.dumps(existing,indent=2),encoding='utf-8')
    print('\nPIPELINE STATUS:',log['status'].upper())
    if log['status']!='success': raise SystemExit(1)

if __name__=='__main__': main()
