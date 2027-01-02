"""Counterfactual accounting on timely observed executable quotes. No production write APIs."""
from collections import Counter
import gzip,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import metrics as m
from delivery import FORMAT
sys.path.insert(0,str(m.PROJECT/'experiments/gate_moe_forward_five/src'))
from account import Account
ROSTER=('VOL','NET','FIX','GATE','REG')
def delivery():
    samples={}
    with gzip.open(m.PRIVATE/'delivery.bin.gz','rb') as f:
        while packet:=f.read(FORMAT.size):
            if len(packet)!=FORMAT.size:raise ValueError('incomplete independent visibility receipt')
            k,t,cap,v=FORMAT.unpack(packet)
            if (k.decode(),t) in samples or not t*10**6<=cap<=v:raise ValueError('invalid visibility evidence')
            samples[k.decode(),t]=v
    return samples
def run():
    window=json.loads((m.PRIVATE/'window.json').read_bytes());start,end=window['start'],window['end']
    timings=delivery();pred=m.load_predictions();out={}
    for k in 'ABCD':
        frames=m.load_frames(k,start,end);out[k]={}
        for name in ('S','E','F3','F5','F10'):
            accounts={key:Account() for key in ROSTER};counts=Counter();by=Counter();open_fills={};reconciled=dict.fromkeys(ROSTER,10000.)
            for t in range(start,end,100):
                f=frames.get(t);q=f[3] if f else None;seen=timings.get((k,t))
                visible=bool(seen and seen<(t+100)*10**6 and q and q['exchange_ms']<=q['receive_ms']<=t
                             and 0<=seen/1e6-q['exchange_ms']<=2000)
                risk=visible and not q.get('capture_entry_veto')
                row=pred.get((k,t));signal=None
                if row:
                    v=row['outputs'][name];finish=v['finish_ns']
                    if (len(v['predictions'])==5 and risk and row['execution_source_ok'] and row['book_ref']==[q['id'],q['exchange_ms'],q['receive_ms']]
                            and t*10**6<=finish<(t+100)*10**6 and max(finish,seen)/1e6-q['exchange_ms']<=2000):
                        signal=v['predictions'];counts['entry_eligible_minutes']+=1
                for key,a in accounts.items():
                    if not risk and a.pending_side:
                        a.pending_side=0;a.last_action='CANCEL';counts['cancel_entry']+=1
                    mid=q['mid'] if visible else None
                    events=a.step(t,mid,None if signal is None else signal[key]['call'])
                    for e in events:
                        kind=e['event'];counts[kind]+=1
                        if kind in ('entry','exit','exit_signal'):
                            assert visible and e['price']==float(q['mid'])
                        if kind=='entry':
                            assert risk and key not in open_fills
                            open_fills[key]=e;by[key]+=1
                        if kind=='exit':
                            position=open_fills.pop(key)
                            delta=position['qty']*(e['price']-position['price'])
                            assert abs(delta-e['pnl'])<1e-8
                            reconciled[key]+=delta
            assert all(abs(a.cash-reconciled[key])<1e-8 for key,a in accounts.items())
            out[k][name]=dict(counts=dict(counts),fills_by_policy=dict(by),total_cash_change=sum(a.cash-10000 for a in accounts.values()),
                final_open_positions=sum(bool(a.position) for a in accounts.values()),pending_entries=sum(bool(a.pending_side) for a in accounts.values()),
                assumptions='flat 10000 per policy; only independently visible quotes; market-side admission ceiling; historical production risk handshakes unobserved')
    visible_stats={}
    for k in 'ABCD':
        values=[(t,(seen-t*10**6)/1e6) for (key,t),seen in timings.items() if key==k]
        origin_values=[lag for t,lag in values if t%60000==0]
        visible_stats[k]=dict(first_witnessed_slot=min((t for t,lag in values),default=None),slot_to_visible_ms=m.stats([lag for t,lag in values]),
             origin_to_visible_ms=m.stats(origin_values),origins_with_visible_frame_under_100ms=sum(v<100 for v in origin_values))
    (m.PRIVATE/'capture-visibility.json').write_text(json.dumps(visible_stats,indent=2))
    return out
if __name__=='__main__':(m.PRIVATE/'modeled.json').write_text(json.dumps(run(),indent=2))
