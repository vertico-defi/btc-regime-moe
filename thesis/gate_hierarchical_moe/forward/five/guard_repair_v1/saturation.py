from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D))
from loop_cases import load,one
mods,tx,rx,f=load(Path(sys.argv[1]));report=[]
for reason in ('false','raised'):
    base,_=one(mods[0],tx,rx,f,60200,reason)
    for saturated in (False,True):
        v,_=one(mods[1],tx,rx,f,60200,reason,history_full=True,sink_full=saturated)
        assert v['digest']==base['digest'] and v['exception']==base['exception'] and v['processed']==2
        report.append(dict(ownership=reason,full_socket=saturated,delivered=len(v['trace']),abort_us=v['abort_us'],parity=True))
print(json.dumps(report,indent=2))
