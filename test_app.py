from fastapi.testclient import TestClient
from app import app, work_once, connect
from contextlib import closing

def test_job(monkeypatch,tmp_path):
    monkeypatch.setenv('DB_PATH',str(tmp_path/'jobs.db'))
    c=TestClient(app); r=c.post('/jobs',json={'values':[1,2,3]}); assert r.status_code==202
    key=r.json()['id']; assert c.get('/jobs/'+key).json()['status']=='queued'
    assert work_once(); assert c.get('/jobs/'+key).json()['result']=='6'; assert not work_once()
    assert c.get('/jobs/missing').status_code==404

def test_retry(monkeypatch,tmp_path):
    monkeypatch.setenv('DB_PATH',str(tmp_path/'jobs.db'))
    c=TestClient(app); key=c.post('/jobs',json={'values':[1]}).json()['id']
    def fail(values): raise ValueError()
    for _ in range(3):
        assert work_once(fail)
        with closing(connect()) as db, db: db.execute('UPDATE jobs SET available=0')
    assert c.get('/jobs/'+key).json()['status']=='failed'
