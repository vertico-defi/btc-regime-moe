"""Passively bracket the first possible simultaneous inference after the observed feed gap."""
import json,sys,time
from pathlib import Path
from contextlib import closing
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/'diagnostics_deployment_20261231T102656Z'))
import observe as obs
s=obs.s
status=json.loads(sorted((out/'private').glob('production-*'))[-1].read_bytes())
last_bad=status['invalid'][-1][1]
target=((last_bad+100+1800000+59999)//60000)*60000
limit=target+30000
with (out/'private/rejoin.jsonl').open('x',buffering=1) as log:
    while s.ms()<limit:
        state=s.c.show(s.c.UNIT)
        if state['ActiveState']!='active' or state['InvocationID']!=status['invocation']:
            print(json.dumps(dict(utc=s.ms(),service_changed=True)),file=log);break
        with closing(s.ledger()) as db:
            slot,ex=db.execute('select t,exchange_ms from ticks order by t desc limit 1').fetchone()
            last=db.execute('select max(t) from decisions').fetchone()[0]
        record=dict(utc=s.ms(),slot=slot,quote_age=s.ms()-ex if ex else None,decision=last)
        print(json.dumps(record),file=log)
        if last>=target:print('Natural rejoin committed',last,flush=True);break
        time.sleep(min(55,max(1,(target+2500-s.ms())/1000)))
