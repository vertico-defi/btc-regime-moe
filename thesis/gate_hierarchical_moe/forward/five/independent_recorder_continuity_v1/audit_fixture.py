"""Feed retained synthetic source records into the shadow's independent receive/ledger audit."""
import json,sys
from bisect import bisect_right
from contextlib import ExitStack
from pathlib import Path
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out))
import qualification as q
from shadow_audit import audit
arm=q.arm
def main():
    models=arm.bind(q.BASE.parents[1]).load()
    from book import parse_book
    original=out/'private/deterministic/D'
    folder=out/'private/audit-replay-acks'
    folder.mkdir()
    meta=json.loads((original/'run.json').read_bytes())
    meta['count']=arm.COUNT
    with ExitStack() as stack:
        def open_at(d,n,mode):return stack.enter_context((d/n).open(mode))
        src=open_at(original,'source.jsonl','r')
        received=open_at(original,'receipts.jsonl','r')
        log=open_at(folder,'input.jsonl','x');arrivals=[]
        for l,r in zip(src,received,strict=True):
            i,issued=json.loads(l);j,at=json.loads(r)
            assert i==j
            received_ms=(at+arm.MS-1)//arm.MS
            book=parse_book(arm.message(i,issued//arm.MS),received_ms)
            print(json.dumps([i,'book',received_ms,at,book],separators=(',',':')),file=log);arrivals.append(at)
        offerlog=open_at(folder,'offers.jsonl','x')
        for line in open_at(original,'producer.jsonl','r'):
            seq,cap,ok,depth,ack,ack_seen=json.loads(line)
            print(json.dumps([seq,cap,ok,True,bisect_right(arrivals,cap),ack,ack_seen]),file=offerlog)
    (folder/'final-ack.json').write_bytes((original/'final-ack.json').read_bytes())
    # Both files are read only. The verification reads the existing committed evidence directly.
    result=audit(folder,models,meta,journal=original/'fixture/tmp/synthetic/D/paper.sqlite3',timing_file=original/'timings.jsonl')
    assert result['committed']==72000 and result['eligible_batches']==90 and result['timely_batches']==89 and result['accounted_events']>0
    arm.dump(out/'shadow-audit-fixture.json',result)
if __name__=='__main__':main()
