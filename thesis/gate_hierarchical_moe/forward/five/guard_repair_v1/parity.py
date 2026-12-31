"""Fresh strict-regression matrix; the separate bounded guard remains offline."""
import json,sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from connected import pair
base=Path(sys.argv[1]);release=here/'private/release'
cases={}
for mode,dest in [('original','healthy')]+[('instrumented',s) for s in ('healthy','blocked','full','unavailable','failed')]:
    key=mode+'-'+dest
    seal=here/'private'/('parity-'+key+'.json')
    if not seal.exists():
        digest, result=pair(base,release,mode,dest,['swap_activity'])
        with seal.open('x') as out:json.dump([digest,result],out)
    cases[key]=json.loads(seal.read_bytes())
assert len({v[0] for v in cases.values()})==1
print(json.dumps({k:v[1] for k,v in cases.items()},indent=2))
