"""Audit guarded cutoffs, paired observation support and durable acknowledgement prefixes."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import arm
from driver import watch,evidence,health
from reconcile import db_read,distribution,lines

def audit(root,name,guard):
    folder=root/name
    assert evidence(folder)==json.loads((root/(name+'-evidence.json')).read_text())
    guard.check()
    meta=json.loads((folder/'run.json').read_text())
    t0=meta['start']
    rows=lines(folder/'timings.jsonl')
    times={r[0]:r[10] for r in rows if r[10] is not None}
    db=db_read(folder/'fixture/tmp/synthetic'/name/'paper.sqlite3')
    committed=[i for i, in db.execute('select seq from captures order by seq')]
    assert committed==[r[0] for r in rows if r[0]<=max(times)]
    assert db.execute('pragma integrity_check').fetchone()==('ok',)
    db.close()
    prod=lines(folder/'producer.jsonl')
    last_ack=-1
    if name=='D':
        assert [p[0] for p in prod if p[2]]==[r[0] for r in rows]==committed
        for seq,cap,accepted,depth,ack,seen in prod:
            assert accepted and last_ack<=ack<=seq and (ack==-1 or times[ack]<=seen)
            last_ack=ack
    samples=lines(next(root.glob(name+'-driver-health-*')))+lines(folder/'health.jsonl')
    alerts=sorted((r for r in samples if r['alerts']),key=lambda r:r['utc_ms'])
    first=alerts[0]
    prev=max((r for r in samples if r['utc_ms']<first['utc_ms'] and not r['alerts']),key=lambda r:r['utc_ms'])
    delta=[a-b for a,b in zip(first['swap'],prev['swap'])]
    assert first['alerts']==['swap'] and sum(delta)>0
    source=lines(folder/'source.jsonl');rx=lines(folder/'receipts.jsonl')
    assert len(source)==len(rx)==len(rows)
    starts=[(v-(t0+i*100-arm.CFG['source_lead_ms'])*arm.MS) for i,v in source]
    transfers=[b[1]-a[1] for a,b in zip(source,rx)]
    assert min(starts)>=0 and min(transfers)>=0
    return dict(processed=len(rows),scheduled=arm.COUNT,committed=len(committed),
          uncommitted_tail=len(rows)-len(committed),durable_last_seq=committed[-1],
          observed_producer_ack=last_ack if prod else None,observed_ack_sequence_valid=True if prod else None,
          observed_queue_peak=max((p[3] for p in prod),default=None),
          terminal_alert=first['alerts'],alert_utc_ms=first['utc_ms'],page_delta=delta,
          page_bytes=os.sysconf('SC_PAGE_SIZE'),memory_available_at_alert_kib=first['mem_kib'],
          disk_free_at_alert_bytes=first['free'],memory_psi_at_alert=first['memory_psi'],io_psi_at_alert=first['io_psi'],
          isolated_evidence_seal_verified=True,source_start_lateness_ms=distribution(starts,arm.MS),
          emit_to_local_receipt_ms=distribution(transfers,arm.MS),
          wall_finish_from_origin_ms=distribution([r[9]-(t0+r[0]*100)*arm.MS for r in rows if r[9] is not None],arm.MS))
def health_pair():
    # Use the established read-only dashboard's path/sidecar safety checks.
    sys.path.insert(0,str(HERE.parent/'dashboard'))
    from vqr_five import _locate_journal
    base=Path.cwd()/'experiments/gate_moe_forward_five/production'
    h=health()
    result=[]
    for i in range(2):
        if i:time.sleep(2)
        panel=h.read()
        row={'sample_utc_ms':panel['utc_ms'],'heartbeat_ms':panel['production_slot'],'guard_alerts':panel['alerts']}
        path,_=_locate_journal(base)
        with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=.2) as db:
            db.execute('pragma query_only=ON')
            row['committed_slot_ms'],row['decision_ms']=db.execute('select (select max(t) from ticks),(select max(t) from decisions)').fetchone()
        db.close()
        result.append(row)
    return result
def main():
    root=HERE/'private'
    guard=watch('interruption-audit')
    try:
        d={n:audit(root,n,guard) for n in arm.CFG['arms']}
        boundaries=range(0,arm.COUNT,600)
        def support(indices):
            out=dict(both_observed=0,D_only_observed=0,A_only_observed=0,neither_observed=0)
            for i in indices:
                seen=[n for n in arm.CFG['arms'] if i<=d[n]['durable_last_seq']]
                key='both_observed' if len(seen)==2 else (seen[0]+'_only_observed' if seen else 'neither_observed')
                out[key]+=1
            return out
        d['paired_support']={'all':support(boundaries),'after_warmup':support(i for i in boundaries if i>=arm.CFG['warmup_slots']-1)}
        d['production_final']=health_pair()
        guard.check()
        print(json.dumps(d,indent=2,allow_nan=False))
    finally:guard.close()
if __name__=='__main__':main()
