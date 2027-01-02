"""One future supervised switch, acceptance and guarded rollback under the approved release."""
from contextlib import closing
from pathlib import Path
import importlib.util,json,os,sqlite3,sys,time,zlib
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import upgrade as u

def batch_ready(path,cut,now_ms):
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=1)) as db:
        rows=db.execute('select t,payload from decisions where t>? order by t desc limit 3',(cut,)).fetchall()
    if len(rows)!=3 or not 0<=now_ms-rows[0][0]<65_000:return False
    for i,(t,b) in enumerate(rows):
        a=json.loads(zlib.decompress(b))
        if (t!=rows[0][0]-60000*i or t%60000 or not a['on_time'] or not 0<=a['finished_ms']-t<100
                or a['timestamp_ms']!=t or set(a['predictions'])!={'VOL','NET','FIX','GATE','REG'}
                or a['continuity_policy']!='bounded-causal-l1-v3'):
            return False
    return True

def execute():
    spec=importlib.util.spec_from_file_location('recorder_switch_acceptance',HERE/'verify.py')
    verify=importlib.util.module_from_spec(spec);spec.loader.exec_module(verify)
    sealed=u.sealed()
    u.switch(True)
    try:
        # Keep at least one hour for a guarded, flat rollback. Avoid expensive polling.
        limit=min(time.time()+4500,sealed['rollback_until']-3600)
        receipt=u.read('effective-release')
        while time.time()<limit:
            for unit in (u.UNIT,u.c.UNIT):
                st=u.c.show(unit)
                u.c.require(st['ActiveState']=='active' and int(st['MainPID'])>0,'service stopped during acceptance')
            if batch_ready(u.s.DB,receipt['capture_slot'],time.time_ns()//10**6):
                result=verify.verify(True)
                u.save('accepted',result)
                return
            time.sleep(5)
        raise RuntimeError('timely inference acceptance window exhausted')
    except BaseException:
        u.switch(False)
        raise
if __name__=='__main__':
    os.umask(0o077)
    u.c.require(Path(sys.executable)==u.c.PY and sys.flags.isolated and sys.dont_write_bytecode,'pinned interpreter required')
    execute()
