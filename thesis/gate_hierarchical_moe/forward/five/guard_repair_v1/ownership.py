from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D))
from loop_cases import load,one
base=Path(sys.argv[1]);mods,tx,rx,fixture=load(base)
sys.path.insert(0,str(base/'recovery'));from test_recover import incident,INV
import recover
cases={}
for phase,t in [('flat',60000),('pending',60100),('exposed',60200)]:
 for kind in ('false','raised'):
    original,changed=[one(m,tx,rx,fixture,t,kind)[0] for m in mods]
    for k in ('digest','check_count','processed','durable','pending','exposed','exception','unclean'):assert original[k]==changed[k]
    # Neither worker returned a clean result. A denial plus a terminal exception cannot establish recovery.
    rows=incident(['swap_activity'])[1:]
    rows[0]['MESSAGE']='RuntimeError: lost original writer lease' if kind=='false' else 'OSError: synthetic ownership failure'
    assert recover.assess_incident(rows,INV,3600000003).checkpoint is None
    cases[phase+'-'+kind]={k:v for k,v in changed.items() if k!='digest'}
print(json.dumps(cases,indent=2))
