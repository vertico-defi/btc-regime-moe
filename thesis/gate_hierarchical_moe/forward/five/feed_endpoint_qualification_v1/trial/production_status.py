"""Read-only bounded operational observations for the qualification window."""
from contextlib import closing
from datetime import datetime,timezone
from pathlib import Path
import json,shutil,subprocess,sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import metrics as m
def native(unit):
    v=subprocess.check_output(['systemctl','--user','show',unit,'-p','Id,MainPID,ActiveState,SubState,InvocationID,FragmentPath'],text=True,timeout=4)
    return dict(row.split('=',1) for row in v.splitlines())
def stamp(t):return datetime.fromtimestamp(t/1000,timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
def measure():
    p=json.loads((m.PRIVATE/'window.json').read_bytes());start,end=p['start'],p['end']
    cmd=['journalctl','--user','-u','gate-five-capture.service','-u','gate-five-local.service','--since',stamp(start),'--until',stamp(end+1000),'-o','json','--no-pager']
    log=[]
    for line in subprocess.check_output(cmd,text=True,timeout=15).splitlines():
        r=json.loads(line);ms=int(r['__REALTIME_TIMESTAMP'])//1000;msg=r['MESSAGE']
        if not start<=ms<end:continue
        reason=next((msg.split('RuntimeError: ',1)[1] for _ in [0] if msg.startswith('RuntimeError: ')),None)
        if reason and 'guard' in reason:log.append(dict(utc=stamp(ms),event=reason,pid=r.get('_PID')))
        if msg.startswith(('Started gate-five-capture.service','Started gate-five-local.service')):log.append(dict(utc=stamp(ms),event=msg.split(' -')[0]))
    cap=native('gate-five-capture.service');paper=native('gate-five-local.service')
    root=m.PROJECT/'experiments/gate_moe_forward_five/production';gen=json.loads((root/'generation.json').read_bytes())
    db=root/gen['folder']/'paper.sqlite3';tape=m.H/'operations_20270101/state/capture.sqlite3'
    history=[]
    for i in range(2):
        with closing(m.ro(db)) as cx,closing(m.ro(tape)) as ca:
            slot=cx.execute('select max(t) from ticks').fetchone()[0]
            t,q=ca.execute('select t,quote from frame order by t desc limit 1').fetchone()
            fresh=ca.execute('select t,quote from frame where t>=? and quote is not null order by t desc limit 1',(t-120000,)).fetchone()
            now=time.time_ns()//1000000
            history.append(dict(sample=now,accounting_slot=slot,recorder_slot=t,frame_has_book=q is not None,last_exchange=json.loads(fresh[1])['exchange_ms'] if fresh else None))
        if not i:time.sleep(.65)
    writer=[]
    if int(paper['MainPID']):
        pid=paper['MainPID']
        for c in Path('/proc',pid,'task',pid,'children').read_text().split():
            try:
                if any(osf.exists() and osf.stat().st_ino==db.stat().st_ino and osf.stat().st_dev==db.stat().st_dev for osf in Path('/proc',c,'fd').iterdir()):writer.append(int(c))
            except FileNotFoundError:pass
    return dict(units=[cap,paper],identified_journal_holders=writer,samples=history,events=log,disk_free=shutil.disk_usage(m.H).free,
        prior_release_sha256=m.H.joinpath('operations_20270102_integrated/proposal.json').is_file() and __import__('hashlib').sha256((m.H/'operations_20270102_integrated/proposal.json').read_bytes()).hexdigest())
if __name__=='__main__':(m.PRIVATE/'production-final.json').write_text(json.dumps(measure(),indent=2))
