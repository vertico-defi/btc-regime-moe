"""Audit all tagged observations and economic actions in the accepted operating window."""
from pathlib import Path
from contextlib import closing
import json
import sys
import zlib

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'operations_20270101'
sys.path.insert(0,str(BASE))
from status import utc,view

def require(test,reason):
    if not test:raise ValueError(reason)

def audit(first,last,folder,cap):
    ranges=[]
    decisions=entries=exits=sampled=low=0
    ram_min=None
    with closing(view(folder/'paper.sqlite3')) as db:
        db.execute('attach database ? as capt',(cap.as_uri()+'?mode=ro',))
        for t,ns,raw,book,x,recv in db.execute(
            "select f.t,f.capture_ns,f.quote,q.book_id,q.exchange_ms,q.receive_ms from capt.frame f left join ticks q on f.t=q.t "
            "where f.t between ? and ? and json_type(f.quote,'$.capture_entry_veto')='object' order by f.t",(first,last)):
            q=json.loads(raw);v=q['capture_entry_veto'];a=v['available_kib']
            require(a>=3840*1024 and 0<=v['memory'][0]<1 and 0<=v['memory'][1]<.5 and
                    0<=v['io'][0]<5 and 0<=v['io'][1]<1 and q['exchange_ms']<=q['receive_ms']<=t<=q['exchange_ms']+2000,
                    'unqualified restricted frame')
            require(t*1_000_000<=ns<(t+100)*1_000_000 and 0<=ns-v['sample_ns']<1_500_000_000 and
                    len(v['swap'])==2 and all(type(n) is int and n>=0 for n in v['swap']),'invalid guard timestamp or physical counters')
            if a<4*1024**2:low+=1
            if book is not None:
                require((book,x,recv)==(str(q['id']),q['exchange_ms'],q['receive_ms']),'paper book differs')
                sampled+=1
            if ranges and ranges[-1]['end']==t-100:
                ranges[-1]['end']=t
                require(ranges[-1]['swap']==v['swap'],'swap changed during restricted stream')
            else:ranges.append(dict(start=t,end=t,swap=v['swap']))
            ram_min=a if ram_min is None else min(ram_min,a)
            record=db.execute('select payload from decisions where t=?',(t,)).fetchone()
            if record:
                event=json.loads(zlib.decompress(record[0]));decisions+=1
                require(not event['risk_allowed'] and not event['on_time'] and len(event['predictions'])==5,
                        'restricted quote admitted entries')
            for (blob,) in db.execute('select payload from events where t=?',(t,)):
                trade=json.loads(zlib.decompress(blob))
                entries+=trade['event'] in ('entry','signal')
                exits+=trade['event']=='exit'
        pauses=[]
        for t,stream,epoch,raw in db.execute(
                "select t,stream,epoch,quote from capt.frame where t between ? and ? and json_type(quote,'$.capture_pause')='object' order by t",(first,last)):
            q=json.loads(raw);p=q['capture_pause'];a=p['first_slot'];b=p['rejoin_ms']
            require(a%100==0 and a<=b<=q['receive_ms']<=t and q['exchange_ms']<=q['receive_ms'] and q.get('capture_entry_veto'),
                    'invalid first genuine sample after hold')
            require(not db.execute('select 1 from capt.frame where t>=? and t<? limit 1',(a,b)).fetchone(),'captured during publication hold')
            previous=db.execute('select stream,epoch from capt.frame where t<? order by t desc limit 1',(a,)).fetchone()
            require(previous and previous[0]==stream and previous[1]<epoch,'hold restarted recorder or reused pre-pause book')
            pauses.append(dict(first_utc=utc(a),rejoined_utc=utc(t),withheld_slots=(t-a)//100,minimum_kib=p['minimum_kib']))
        require(entries==0,'entry or order signal during resource veto')
        return dict(publication_holds=pauses,tagged_slots=sum((s['end']-s['start'])//100+1 for s in ranges),blocked_intervals=len(ranges),
                    actually_low_slots=low,minimum_available_kib=ram_min,observed_by_paper=sampled,blocked_decisions=decisions,
                    restricted_entries_or_signals=entries,ordinary_exits=exits)

if __name__=='__main__':
    r=json.loads((HERE/'accepted.json').read_bytes())['report']
    prod=HERE.parents[2]/'experiments/gate_moe_forward_five/production'
    folder=prod/json.loads((prod/'generation.json').read_bytes())['folder']
    require(folder.resolve()==folder and folder.parent==prod,'invalid generation')
    print(json.dumps(audit(r['first_slot'],r['slot'],folder,BASE/'state/capture.sqlite3')))
