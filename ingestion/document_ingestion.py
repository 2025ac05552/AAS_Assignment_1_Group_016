import hashlib, json, math, re, sqlite3, sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT=Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path: sys.path.insert(0,str(PROJECT_ROOT))
from utils.project_io import read_json, load_settings

TOKEN_RE=re.compile(r"[a-zA-Z0-9+#.-]+")

def tokens(text): return [t.lower() for t in TOKEN_RE.findall(text or '')]
def hashed_vector(text, dimensions=256):
    counts=Counter(tokens(text)); vec={}
    for term,count in counts.items():
        index=int(hashlib.sha256(term.encode()).hexdigest()[:8],16)%dimensions
        vec[str(index)]=vec.get(str(index),0)+count
    norm=math.sqrt(sum(v*v for v in vec.values())) or 1.0
    return {k:round(v/norm,8) for k,v in vec.items()}

def docs_from_records(source_name, records, id_field, text_fields):
    docs=[]
    for r in records:
        pieces=[]
        for field in text_fields:
            value=r.get(field)
            if isinstance(value,list): pieces.append(' '.join(map(str,value)))
            elif isinstance(value,dict): pieces.append(json.dumps(value,ensure_ascii=False))
            elif value: pieces.append(str(value))
        text=' '.join(pieces).strip()
        if text:
            docs.append({'document_id':str(r.get(id_field,'unknown')),'source_type':source_name,'text':text,'metadata':{k:r.get(k) for k in ('employee_id','case_id','jd_id','module_id','poc_id') if r.get(k) is not None}})
    return docs

def main():
    sources=[
      ('resume', 'data/silver/employee_role/resumes.json','resume_id',['education','skills','projects','certifications','experience_summary']),
      ('job_description','data/silver/employee_role/job_descriptions.json','jd_id',['role_title','department','role_level','required_skills','responsibilities']),
      ('meeting_note','data/silver/adhoc/meeting_notes.json','document_id',['title','content','notes','summary']),
      ('transcript','data/silver/adhoc/transcripts.json','document_id',['title','content','transcript','summary']),
      ('knowledge_transfer','data/silver/adhoc/knowledge_transfer.json','document_id',['title','content','topics','summary']),
      ('poc_brief','data/silver/projects/poc_briefs.json','poc_id',['title','business_objective','target_technology','expected_deliverables','success_criteria'])
    ]
    docs=[]
    for typ,path,idf,fields in sources: docs += docs_from_records(typ,read_json(path,[]),idf,fields)
    dbpath=PROJECT_ROOT/load_settings()['document_database']; dbpath.parent.mkdir(parents=True,exist_ok=True)
    conn=sqlite3.connect(dbpath)
    try:
        conn.execute('CREATE TABLE IF NOT EXISTS documents (document_key TEXT PRIMARY KEY, document_id TEXT, source_type TEXT, text TEXT, metadata_json TEXT, vector_json TEXT)')
        conn.execute('DELETE FROM documents')
        rows=[]
        for d in docs:
            key=f"{d['source_type']}:{d['document_id']}"
            rows.append((key,d['document_id'],d['source_type'],d['text'],json.dumps(d['metadata']),json.dumps(hashed_vector(d['text']))))
        conn.executemany('INSERT INTO documents VALUES (?,?,?,?,?,?)',rows)
        conn.commit()
    finally: conn.close()
    print('DOCUMENTS INDEXED:',len(docs))
    print('STORE:',dbpath)
    print('Representation: deterministic hashed term vectors; no external embedding service required.')

if __name__=='__main__': main()
