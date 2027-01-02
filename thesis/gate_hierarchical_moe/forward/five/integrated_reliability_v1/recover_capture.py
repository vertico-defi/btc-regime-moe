"""Timer companion for the public recorder. Native start only, with a durable rate ledger."""
from contextlib import closing,contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import capture
UNIT='gate-five-capture.service'
HOOK='gate-five-capture-recover.service'
TRIGGER='gate-five-recovery.service'
TIMER='gate-five-recovery.timer'
UNITS=Path.home()/'.config/systemd/user'
RUNTIME=ROOT.parents[2]/'experiments/macrohft_benchmark/.venv311/bin/python'
STATE=capture.STATE
FIELDS='Id,ActiveState,SubState,MainPID,InvocationID,UnitFileState,FragmentPath,DropInPaths,Job,NeedDaemonReload,Result,ExecMainPID,ExecMainStatus,ExecMainCode,ExecMainExitTimestampMonotonic,Restart'

class ResourcesNotReady(RuntimeError):
    pass

def require(ok,reason):
    if not ok:
        raise RuntimeError(reason)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def private(path,directory=False):
    st=path.lstat()
    require(path.resolve()==path and st.st_uid==os.getuid() and not st.st_mode & 0o077
            and (stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode)),
            'unsafe private path: '+path.name)

def show(unit):
    output=subprocess.check_output(['systemctl','--user','show',unit,'-p',FIELDS],text=True,timeout=5)
    return dict(row.split('=',1) for row in output.splitlines())

def authority():
    name='gate-five-integrated-capture-recovery'
    cred=ROOT/'capture-recovery.cred'
    private(cred)
    grant=json.loads(subprocess.check_output(['systemd-creds','--user','--name='+name,'decrypt',str(cred),'-'],timeout=5))
    require(grant['scope']=='known recorder transient only' and grant['uid']==os.getuid()
            and grant['issued']<=time.time()<=grant['until'],'recovery authorization')
    require(grant['release']==sha(ROOT/'release.json'),'release binding')
    required={ROOT/n for n in ('recover_capture.py','capture.py','capture-sources.json','bounded_tape.py',UNIT,HOOK,TRIGGER)}
    installed={UNITS/n for n in (UNIT,HOOK,TRIGGER,TIMER)}
    require({Path(p) for p in grant['files']}==required|installed,'recovery binding set')
    for p,digest in grant['files'].items():
        p=Path(p)
        require(p.resolve()==p and sha(p)==digest,'changed recovery binding')
    for unit in (UNIT,HOOK,TRIGGER,TIMER):
        state=show(unit)
        require(state['Id']==unit and state['NeedDaemonReload']=='no' and not state['DropInPaths']
                and state['FragmentPath']==str(UNITS/unit),'native unit differs')
    for path,digest in json.loads((ROOT/'capture-sources.json').read_bytes()).items():
        p=Path(path)
        require(p.resolve()==p and sha(p)==digest,'changed recorder dependency')

def incident(st,rows,boot,mono_us,unit=UNIT,unit_file_state='enabled'):
    require(st['Id']==unit and st['ActiveState']==st['SubState']=='failed' and st['MainPID']=='0'
            and not st['Job'] and st['Restart']=='no' and st['UnitFileState']==unit_file_state,'unexpected failed unit')
    inv=st['InvocationID']
    require(re.fullmatch('[a-f0-9]{32}',inv) and st['Result']=='exit-code'
            and st['ExecMainCode']=='1' and st['ExecMainStatus']=='75' and int(st['ExecMainPID'])>0,
            'ALERT unknown recorder failure')
    end=int(st['ExecMainExitTimestampMonotonic'])
    trusted=[r for r in rows if r.get('_SYSTEMD_INVOCATION_ID')==inv and r.get('_SYSTEMD_USER_UNIT')==unit
             and r.get('_BOOT_ID')==boot and r.get('_PID')==st['ExecMainPID'] and r.get('_UID')==str(os.getuid())]
    require(len(trusted)==1 and trusted[0].get('MESSAGE','').removeprefix('CAPTURE_TRANSIENT ') in capture.TRANSIENT
            and trusted[0]['MESSAGE'].startswith('CAPTURE_TRANSIENT ')
            and 0<int(trusted[0]['__MONOTONIC_TIMESTAMP'])<=mono_us and 0<end<=mono_us
            and abs(int(trusted[0]['__MONOTONIC_TIMESTAMP'])-end)<5_000_000,'ALERT unmatched recorder incident')
    return end

def policy(history,legacy,inv,now,age):
    """No lifetime quota. Apply fresh backoff from the failure and the hourly rate cap."""
    times=sorted([row[1] for row in history]+list(legacy))
    require(age>=0 and all(0<=t<=now for t in times),'recovery clock regression')
    previous=[row for row in history if row[0]==inv]
    if any(row[2]=='dispatched' for row in previous):
        return 'duplicate_incident',0
    recent=[t for t in times if now-t<3600]
    if len(recent)>=2:
        return 'hourly_budget',recent[-2]+3600-now
    # Escalation expires after six quiet hours. Every new incident still needs fresh proof.
    count=sum(now-t<21600 for t in times)
    delay=min(3600,300*2**min(4,count))
    wait=max(0,delay-age)
    if previous:
        wait=max(wait,max(row[1] for row in previous)+delay-now)
    if wait:
        return 'progressive_backoff',wait
    return 'eligible',0

def ledger(db):
    db.execute('pragma synchronous=FULL')
    db.execute('create table if not exists attempt(id integer primary key,inv text not null,stamp real not null,status text not null check(status in ("reserved","dispatched")))')
    require(db.execute('pragma quick_check').fetchall()==[('ok',)],'ALERT invalid recovery ledger')

def dispatch(db,inv,age,legacy,preflight,same,start,clock=time.time):
    def decision():
        return policy(db.execute('select inv,stamp,status from attempt').fetchall(),legacy,inv,clock(),age())
    reason,wait=decision()
    if reason!='eligible':
        return reason,wait
    with preflight():
        same()
        db.execute('begin immediate')
        try:
            reason,wait=decision()
            if reason!='eligible':
                db.rollback()
                return reason,wait
            ticket=db.execute('insert into attempt(inv,stamp,status) values(?,?,"reserved")',(inv,clock())).lastrowid
            db.commit()
        except BaseException:
            db.rollback()
            raise
    # Retain the dispatch mutex across release of the recorder lock and native start.
    same()
    start()
    db.execute('update attempt set status="dispatched" where id=?',(ticket,))
    db.commit()
    return 'start_dispatched',0

@contextmanager
def preflight():
    lock=STATE/'capture.lock'
    dbpath=capture.DB
    private(lock);private(dbpath)
    with lock.open('rb') as fd:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        require(not os.path.lexists(STATE/'capture-v4-fatal.json'),'ALERT unresolved recorder fatal alert')
        capture.validate_prefix(dbpath)
        prior=None
        for i in range(3):
            s=capture.health(STATE,capture.CAP)
            ready=(not capture.hard_reason(s) and s['available_kib']>=4*1024**2
                   and s['memory'][0]<1 and s['memory'][1]<.5 and s['io'][0]<5 and s['io'][1]<1
                   and (prior is None or s['swap']==prior))
            if not ready:
                raise ResourcesNotReady('resource_recheck_held')
            prior=s['swap']
            if i<2:
                time.sleep(3)
        yield

def recover():
    st=show(UNIT)
    if st['ActiveState']!='failed':
        require(st['ActiveState'] in ('active','activating','deactivating'),'ALERT recorder inactive; inspect stop intent')
        return 'no_failed_incident',0
    authority()
    inv=st['InvocationID']
    require(re.fullmatch('[a-f0-9]{32}',inv),'invalid invocation')
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    query=['journalctl','--user','-b','_SYSTEMD_INVOCATION_ID='+inv,'-n','33','-o','json','--no-pager']
    rows=list(map(json.loads,subprocess.check_output(query,text=True,timeout=10).splitlines()))
    require(len(rows)<33,'ALERT unexpected recorder journal volume')
    end=incident(st,rows,boot,time.monotonic_ns()//1000)
    private(STATE,True)
    base=STATE/'capture-recovery-v4'
    base.mkdir(mode=0o700,exist_ok=True)
    private(base,True)
    def same():
        authority()
        fresh=show(UNIT)
        require(all(fresh[k]==st[k] for k in FIELDS.split(',')),'recorder changed before dispatch')
    def start():
        subprocess.run(['systemctl','--user','--job-mode=fail','start',UNIT],check=True,timeout=15)
    with (base/'dispatch.lock').open('a') as lock:
        private(base/'dispatch.lock')
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        old=STATE/'capture-recovery'
        private(old,True)
        stamps=[]
        for path in old.iterdir():
            private(path)
            stamps.append(json.loads(path.read_bytes())['time'])
        store=base/'attempts.sqlite3'
        if store.exists() or store.is_symlink():private(store)
        with closing(sqlite3.connect(store,isolation_level=None,timeout=1)) as db:
            ledger(db)
            try:
                return dispatch(db,inv,lambda:time.monotonic()-end/1e6,stamps,preflight,same,start)
            except ResourcesNotReady:
                return 'resource_recheck_held',300

if __name__=='__main__':
    os.umask(0o077)
    require(Path(sys.executable)==RUNTIME and sys.flags.isolated and sys.dont_write_bytecode,'pinned interpreter')
    try:
        reason,seconds=recover()
        print(json.dumps(dict(recorder_recovery=reason,recheck_after_seconds=round(seconds,2))),flush=True)
    except Exception as exc:
        print('CAPTURE_RECOVERY_ALERT '+str(exc),file=sys.stderr,flush=True)
        sys.exit(1)
