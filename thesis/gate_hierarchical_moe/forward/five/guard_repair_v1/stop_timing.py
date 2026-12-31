from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D))
from connected import pair
base=Path(sys.argv[1]);timings={}
expected=json.loads((D/'private/parity-original-healthy.json').read_bytes())[0]
for mode,dest in [('original','blocked'),('instrumented','blocked'),('instrumented','full')]:
    dig,row=pair(base,D/'private/release',mode,dest,['swap_activity'])
    assert dig==expected
    timings[mode+'-'+dest]={k:row[k] for k in ('trigger_to_eof_us','trigger_to_begin_drain_us','receipts')}
print(json.dumps(timings,indent=2))
