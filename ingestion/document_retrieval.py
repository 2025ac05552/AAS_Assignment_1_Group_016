import json, math, sqlite3, sys
from pathlib import Path
PROJECT_ROOT=Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path: sys.path.insert(0,str(PROJECT_ROOT))
from ingestion.document_ingestion import hashed_vector
from utils.project_io import load_settings

def cosine(a,b):
    return sum(v*b.get(k,0) for k,v in a.items())

def search_documents(query, top_k=5, source_type=None):
    db=PROJECT_ROOT/load_settings()['document_database']
    conn=sqlite3.connect(db); conn.row_factory=sqlite3.Row
    try:
        sql='SELECT * FROM documents'; params=[]
        if source_type: sql+=' WHERE source_type=?'; params.append(source_type)
        rows=conn.execute(sql,params).fetchall()
    finally: conn.close()
    q=hashed_vector(query)
    scored=[]
    for r in rows:
        score=cosine(q,json.loads(r['vector_json']))
        if score>0: scored.append({'document_id':r['document_id'],'source_type':r['source_type'],'score':round(score,4),'text':r['text'],'metadata':json.loads(r['metadata_json'])})
    return sorted(scored,key=lambda x:x['score'],reverse=True)[:top_k]

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(); parser.add_argument('query'); parser.add_argument('--top-k',type=int,default=5); args=parser.parse_args()
    for result in search_documents(args.query,args.top_k): print(json.dumps(result,ensure_ascii=False))
