"""Public quotes only. Test a finite worker plus a supervised, signalled restart."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess as sp
import sys
import time
from decimal import Decimal
from tempfile import mkdtemp

BASE=Path(__file__).resolve().parent

def require(test,reason):
    if not test:
        raise RuntimeError(reason)

def inspect(directory):
    dbpath=(Path(directory)/'paper.sqlite3').resolve()
    db=sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True)
    try:
        require(db.execute('pragma quick_check').fetchall()==[('ok',)],'database consistency')
        require(not db.execute('select count(*) from events').fetchone()[0],'unexpected account events')
        sessions=[r[0] for r in db.execute('select event from sessions order by rowid')]
        cp=json.loads(db.execute("select v from meta where k='checkpoint'").fetchone()[0])
        require(cp['accounts']=={},'feed-only pilot has accounts')
        best=contiguous=valid=skipped=0
        lag=[]
        prev=None
        for t,src,recv,bid,ask in db.execute('select t,exchange_ms,receive_ms,bid,ask from grid order by t'):
            require(t%100==0,'misaligned timestamp')
            if prev is not None and t!=prev+100:
                skipped+=(t-prev)//100-1
                contiguous=0
            prev=t
            if src is None:
                require(recv is bid is ask is None,'partial book')
                contiguous=0
                continue
            require(src<=recv<=t and t-src<=2000,'noncausal or stale')
            require(0<Decimal(bid)<Decimal(ask),'crossed book')
            valid+=1
            contiguous+=1
            lag.append(recv-src)
            best=max(best,contiguous)
        require(cp['t']==prev,'grid checkpoint discrepancy')
        require(valid>0,'no accepted quote')
        return dict(sessions=sessions,valid_slots=valid,skipped_ticks=skipped,longest_run=best,
                    min_lag_ms=min(lag),max_lag_ms=max(lag),last=prev)
    finally:
        db.close()

def acquire_after(directory):
    with open(Path(directory)/'writer.lock','r') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)

def panel(folder):
    return json.loads((folder/'panel.json').read_text())

def wait_for(child,folder,criterion,seconds=40):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        require(child.poll() is None,'worker exited before readiness')
        if (folder/'panel.json').exists():
            state=panel(folder)
            if state['running'] and state['writer_pid']==child.pid and criterion(state):
                return state
        time.sleep(.15)
    raise RuntimeError('timeout waiting for a usable book and live writer')

def main():
    os.umask(0o077)
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--parent',type=Path,default=BASE/'private')
    args=ap.parse_args()
    args.parent.mkdir(exist_ok=True,parents=True)
    folder=Path(mkdtemp(prefix='pilot-',dir=args.parent.resolve()))
    print('Pilot',folder,flush=True)
    cmd=[sys.executable,'-Bu',str(BASE/'monitor.py'),'feed','--dir',str(folder)]
    results=[]
    for run in (1,2):
        with (folder/f'worker{run}.log').open('x') as out:
            p=sp.Popen(cmd+(['--seconds','90'] if run==1 else []),stdout=out,stderr=sp.STDOUT)
            try:
                first=wait_for(p,folder,lambda state:state['streak']>=10)
                if run==1:
                    duplicate=sp.run(cmd,timeout=10,capture_output=True,text=True)
                    require(duplicate.returncode!=0 and 'another worker already owns' in duplicate.stderr,'duplicate process protection failed')
                    view=sp.run([sys.executable,'-B',str(BASE/'monitor.py'),'view','--dir',str(folder),'--once'],
                                timeout=10,capture_output=True,text=True,check=True)
                    require('FEED ONLY' in view.stdout and 'STOPPED' not in view.stdout,'viewer not live')
                    wait_for(p,folder,lambda s:s['t']>first['t'])
                    require(p.wait(timeout=110)==0,'finite worker failed')
                else:
                    require(first['t']>results[0]['last'],'restart did not advance')
                    start=time.monotonic()
                    p.send_signal(signal.SIGTERM)
                    require(p.wait(timeout=20)==0,'SIGTERM shutdown failed')
                    print('Exit confirmed in %.3f seconds'%(time.monotonic()-start),flush=True)
            finally:
                # Only a child created for this unique, isolated pilot can be cleaned up.
                if p.poll() is None:
                    p.terminate()
                    try:
                        p.wait(timeout=15)
                    except sp.TimeoutExpired:
                        p.kill()
                        p.wait()
            acquire_after(folder)
            status=panel(folder)
            require(status['writer_pid']==p.pid and not status['running'],'stopped panel missing')
            require(' STOPPED messages ' in (folder/f'worker{run}.log').read_text(),'missing final receipt')
            result=inspect(folder)
            require(result['sessions']==['start','stop']*run,'unbalanced session history')
            require(result['longest_run']>=601,'less than sixty continuous seconds')
            result.update(exit_code=p.returncode,messages=status['received'],reconnects=status['reconnects'],
                          rejected=status['rejected'],lock_released=True)
            results.append(result)
            print('Pilot stage',run,json.dumps(result),flush=True)
    require(results[1]['valid_slots']>results[0]['valid_slots'],'no usable post-restart quote')
    (folder/'passed.json').write_text(json.dumps(results,indent=2))
    print('PILOT_VERIFIED',flush=True)

if __name__=='__main__':
    main()
