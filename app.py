import os, sqlite3, time, uuid, json
from contextlib import closing
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
app = FastAPI(title="TaskForge")
def connect():
    db=sqlite3.connect(os.getenv("DB_PATH", "taskforge.db"), timeout=10)
    db.row_factory=sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, payload TEXT NOT NULL, status TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, available REAL NOT NULL, lease REAL, result TEXT, error TEXT)")
    return db
class Job(BaseModel):
    values: list[int] = Field(min_length=1, max_length=1000)
@app.post('/jobs', status_code=202)
def submit(job: Job):
    key=str(uuid.uuid4())
    with closing(connect()) as db, db:
        db.execute("INSERT INTO jobs(id,payload,status,available) VALUES(?,?,'queued',?)",(key,json.dumps(job.values),time.time()))
    return {"id":key,"status":"queued"}
@app.get('/jobs/{key}')
def status(key: str):
    with closing(connect()) as db:
        row=db.execute("SELECT id,status,attempts,result,error FROM jobs WHERE id=?",(key,)).fetchone()
    if not row: raise HTTPException(404,"Job not found")
    return dict(row)
def work_once(handler=sum):
    now=time.time()
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("UPDATE jobs SET status='failed',error='lease expired' WHERE status='running' AND lease<? AND attempts>=3",(now,))
        row=db.execute("SELECT * FROM jobs WHERE (status='queued' AND available<=?) OR (status='running' AND lease<? AND attempts<3) ORDER BY available LIMIT 1",(now,now)).fetchone()
        if not row: return False
        attempt=row['attempts']+1
        db.execute("UPDATE jobs SET status='running',attempts=?,lease=? WHERE id=?",(attempt,now+30,row['id']))
    try:
        result=json.dumps(handler(json.loads(row['payload'])))
        state,error,available='succeeded',None,now
    except Exception as exc:
        result,state,error,available=None,('failed' if attempt>=3 else 'queued'),type(exc).__name__,time.time()+2**attempt
    with closing(connect()) as db, db:
        db.execute("UPDATE jobs SET status=?,result=?,error=?,available=?,lease=NULL WHERE id=? AND attempts=? AND status='running'",(state,result,error,available,row['id'],attempt))
    return True
if __name__=='__main__':
    while True:
        if not work_once(): time.sleep(.25)
