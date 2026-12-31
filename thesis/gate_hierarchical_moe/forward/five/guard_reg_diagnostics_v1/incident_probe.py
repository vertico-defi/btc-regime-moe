"""Bound the historical guard samples by writer session and event timestamps."""
from pathlib import Path
import json
import sys

def window(path,t,span=8000):
    with path.open('rb') as f:
        end=path.stat().st_size
        lo,hi=0,end
        while hi-lo>32768:
            mid=(lo+hi)//2
            f.seek(mid);f.readline();pos=f.tell();line=f.readline()
            if line and json.loads(line)['utc_ms']<t-span:lo=pos
            else:hi=mid
        f.seek(lo)
        out=[]
        for _ in range(250):
            line=f.readline()
            if not line:break
            row=json.loads(line)
            if row['utc_ms']>t+span:break
            if row['utc_ms']>=t-span:out.append(row)
        return out
def main(project):
    prod=project/'experiments/gate_moe_forward_five/production'
    d=prod/json.loads((prod/'generation.json').read_text())['folder']
    t=1798669320200
    events=[json.loads(line) for line in (d/'process_events.jsonl').read_text().splitlines()[-200:]]
    near=[e for e in events if abs(e['utc_ms']-t)<5000 and e.get('normal_drain')]
    assert len(near)==1
    e=near[0]; panels=[json.loads(p.read_bytes()) for p in (d/'panels').glob('*/panel.json')]
    matches=[p for p in panels if p.get('writer_pid')==e['pid'] and p.get('last_slot_ms')==t]
    assert len(matches)==1
    panel=matches[0]
    assert panel['writer_pid']==e['pid'] and panel['last_slot_ms']==t and panel['normal_drain']
    started=[v for v in events if v.get('session_id')==e['session_id'] and v.get('pid')==e['pid'] and v['utc_ms']<t]
    assert started
    rows=window(d/'operational_health.jsonl',t)
    return dict(stop_ms=e['utc_ms'],last_slot_ms=t,identity_joined=True,writer_pid=e['pid'],
          panel_risk=panel['risk']['alerts'],samples=[dict(utc_ms=r['utc_ms'],sample_minus_last_slot_ms=r['utc_ms']-t,
          available_kib=r['sample']['mem_available_kib'],memory_psi=r['sample']['memory_psi'],io_psi=r['sample']['io_psi'],
          swap_pages=r['sample']['swap_pages'],alerts=r['alerts'],risk_allowed=r['allow_new']) for r in rows],
          monitor_scope='worker-side operational log in session time window; no per-row parent-sampler identity')
if __name__=='__main__':print(json.dumps(main(Path(sys.argv[1]).resolve()),indent=2))
