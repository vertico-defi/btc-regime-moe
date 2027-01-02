"""One-way isolated model worker. Outputs prospective probabilities only."""
from pathlib import Path
import json,os,sys,time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from policies import Policy,AGES,BASE
from common import models,encoded
from scorer import restrict
def run(fd,out,ready):
    model=models()
    # Resolve lazy numerical imports before disabling all path opens and socket creation.
    probe=Policy('E',model)
    for i in range(31):
        t=(100+i)*60000;probe.step('synthetic',t,dict(exchange_ms=t,receive_ms=t,bid='1',ask='3',mid='2',bid_size='4',ask_size='6'),True)
    policies={s:{n:Policy(n,model) for n in AGES} for s in 'ABCD'}
    restrict(fd,out,ready)
    try:os.open('/dev/null',os.O_WRONLY)
    except PermissionError:pass
    else:raise RuntimeError('unconfined worker')
    os.write(ready,b'R');os.close(ready)
    while True:
        packet=os.read(fd,65536)
        if packet==b'END':return
        if not packet:raise ValueError('unexpected disconnected router')
        bootstrap,s,session,t,book,strict,cap,entry=json.loads(packet);results={}
        for name,p in policies[s].items():
            began=time.time_ns();row=p.step(session,t,book,strict);finish=time.time_ns()
            row.update(began_ns=began,finish_ns=finish)
            results[name]=row
        if bootstrap:
            if any(row['predictions'] for row in results.values()):raise RuntimeError('retrospective forecasts prohibited')
            continue
        rec=dict(source=s,session=session,t=t,strict=bool(strict),cap=cap,execution_source_ok=entry,
                 book_ref=[book['id'],book['exchange_ms'],book['receive_ms']] if book else None,outputs=results)
        raw=encoded(rec)+b'\n'
        if os.write(out,raw)!=len(raw):raise OSError('incomplete forecast evidence')
        os.fdatasync(out)
if __name__=='__main__':run(*map(int,sys.argv[1:]))
