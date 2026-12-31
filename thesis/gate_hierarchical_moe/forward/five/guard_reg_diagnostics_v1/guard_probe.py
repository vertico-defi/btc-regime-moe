"""Read-only incident classifier fixtures and a scoped log census. Never dispatch recovery."""
import ast
from collections import Counter
import json
from pathlib import Path
import sys

def diagnose(base,window):
    sys.path.insert(0,str(base/'recovery'))
    from test_recover import incident,INV
    from recover import assess_incident,HEARTBEAT,GUARD_PREFIX
    now=3600000003
    def verdict(alerts):
        return assess_incident(incident(alerts),INV,now).reason
    mixed=sorted(HEARTBEAT|{'handover_authorization_unverified','io_pressure'})
    cases={key:verdict(a) for key,a in [('resource',['io_pressure']),('heartbeat',sorted(HEARTBEAT)),
            ('resource_plus_identity',mixed),('warning_serialized_as_empty_alerts',[])]}
    assert cases==dict(resource='eligible',heartbeat='eligible',resource_plus_identity='incident evidence unmatched',
                       warning_serialized_as_empty_alerts='incident evidence unmatched')
    rows=incident(['memory_pressure'])
    rows.pop(0)
    assert assess_incident(rows,INV,now).reason=='incident evidence unmatched'
    cases['missing_clean_checkpoint']='incident evidence unmatched'
    reasons=Counter()
    limit=starts=0
    for line in window.read_text().splitlines():
        msg=json.loads(line)['MESSAGE']
        if msg.startswith(GUARD_PREFIX):
            alerts=ast.literal_eval(msg[len(GUARD_PREFIX):])
            reasons[' + '.join(sorted(alerts)) or 'empty alert list']+=1
        elif msg.startswith('Started '):starts+=1
        elif 'Start request repeated too quickly.' in msg:limit+=1
    return dict(cases=cases,window_start_utc='2026-12-30 06:15',window_end_utc='2026-12-31 06:15',
                recorded_starts=starts,start_limit_notices=limit,guard_exits=dict(reasons))
if __name__=='__main__':print(json.dumps(diagnose(*(Path(v).resolve() for v in sys.argv[1:])),indent=2))
