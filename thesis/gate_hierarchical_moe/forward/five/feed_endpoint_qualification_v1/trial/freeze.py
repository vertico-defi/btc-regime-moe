"""Preserve only A's bounded committed comparison interval and one baseline counter row."""
from contextlib import closing
from pathlib import Path
import hashlib,json,os,sqlite3,sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import metrics as m
from collect45 import guard
def freeze():
    os.umask(0o077);guard()
    info=json.loads((m.PRIVATE/'window.json').read_bytes());s,e=info['start'],info['end']
    assert time.time_ns()//1000000>=e
    path=m.PRIVATE/'A.window.db';tmp=m.PRIVATE/'A.window.pending'
    assert not path.exists() and not tmp.exists()
    with closing(m.ro(m.H/'operations_20270101/state/capture.sqlite3')) as src,closing(sqlite3.connect(tmp)) as db:
        src.execute('begin')
        db.execute('pragma max_page_count=6144')
        db.execute('create table frame(t integer primary key,capture_ns integer,stream text,epoch integer,quote,accepted integer,reconnects integer)')
        sql='select t,capture_ns,stream,epoch,quote,accepted,reconnects from frame '
        for cur in (src.execute(sql+'where t<? order by t desc limit 1',(s,)),src.execute(sql+'where t>=? and t<? order by t',(s,e))):
            db.executemany('insert into frame values(?,?,?,?,?,?,?)',cur)
        db.commit()
        assert db.execute('pragma quick_check').fetchall()==[('ok',)]
        assert db.execute('select count(*) from frame where t>=?',(s,)).fetchone()==src.execute('select count(*) from frame where t>=? and t<?',(s,e)).fetchone()
    os.link(tmp,path);tmp.unlink()
def manifest():
    p=m.PRIVATE;paths=[x for x in sorted(p.iterdir()) if x.name!='evidence-sha256.json' and x.is_file() and not x.name.endswith(('-wal','-shm','.status'))]
    result={}
    for path in paths:
        h=hashlib.sha256()
        with path.open('rb') as f:
            while v:=f.read(262144):h.update(v)
        result[path.name]=h.hexdigest()
    with (p/'evidence-sha256.json').open('x') as out:json.dump(result,out,sort_keys=True,indent=2)
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1:]==['manifest']:manifest()
    else:freeze()
