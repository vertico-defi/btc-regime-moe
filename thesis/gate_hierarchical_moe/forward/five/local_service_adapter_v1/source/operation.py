"""Acceptance of one running five-policy cohort using committed prospective ticks."""
from contextlib import closing
from decimal import Decimal
import json
import subprocess
import time
import zlib

from unit_adapter import require


def unpack(raw):
    return json.loads(zlib.decompress(raw))


def joint(t,a,roster):
    return (a['timestamp_ms']==t and t<=a['finished_ms']<t+100 and a['on_time'] and
            a['risk_allowed'] and set(a['predictions'])==set(roster))


def verify(folder,dashboard_command=None):
    from assess_pilot_five import same
    from features import Clock
    from five_models import load, ROSTER
    from independent_oracle import predict
    from production_views import open_database,snapshot
    from production_cli import show
    from service_identity import owner_is_held,proc_identity
    from account import Account
    import numpy as np
    # Open a read-only dashboard frame twice. Confirm its owner and feed progress
    # independently of the display process before doing the larger causal replay.
    def frame():
        if dashboard_command is None:
            show(folder,synthetic=True)
        else:
            result=subprocess.run(dashboard_command,check=True,capture_output=True,text=True,timeout=10)
            require(all(any(line.split()[:1]==[key] for line in result.stdout.splitlines()) for key in ROSTER),
                    'dashboard did not display five account rows')
        s=snapshot(folder)
        panels=[]
        for path in (folder/'panels').glob('*/panel.json'):
            panel=json.loads(path.read_bytes())
            pid=panel['writer_pid']
            if panel.get('running') and 0<=time.time()*1000-panel['last_slot_ms']<=3000 and all(
                    owner_is_held(p,pid) for p in (folder/'writer.lock',folder.parent/'single_writer.lock')):
                panels.append((pid,proc_identity(pid)['ticks'],panel['accepted_messages']))
        require(len(panels)==1 and len(s['accounts'])==5 and not s['faulted'] and
                s['exchange_ms'] is not None and 0<=time.time()*1000-s['exchange_ms']<=3000,
                'active dashboard, quotes or exclusive writer unconfirmed')
        return s,panels[0]
    a,old=frame()
    time.sleep(2)
    b,new=frame()
    require(old[:2]==new[:2] and new[2]>old[2] and b['timestamp_ms']>a['timestamp_ms'] and
            b['exchange_ms']>a['exchange_ms'],'dashboard reopen failed to observe progress')
    t0=b['t0_ms']
    model=load()
    with closing(open_database(folder)) as db:
        db.execute('begin')
        require(db.execute('select id from cohort_plans limit 2').fetchall()==[('five',)],
                'unexpected number or identity of cohort plans')
        first=None
        batch=[]
        latencies=[]
        for t,raw in db.execute('select t,payload from decisions order by t'):
            action=unpack(raw)
            if t<t0:
                require(not joint(t,action,ROSTER) and not action['enrolled'],'eligible minute skipped')
                posterior,reset=model.hmm.update(t,action['features']['hmm_emission'])
                require(same(posterior,action['state']) and reset==action['state_reset'],'prior state mismatch')
                continue
            if t==t0:
                first=action
                require(first['enrolled']==['five'] and joint(t,first,ROSTER),'invalid first enrollment')
            else:
                require(not action['enrolled'],'duplicate enrollment')
            if not joint(t,action,ROSTER) or (batch and t-batch[-1]!=60000):
                batch.clear()
                latencies.clear()
            if joint(t,action,ROSTER):
                batch.append(t)
                latencies.append(action['finished_ms']-t)
                if len(batch)==3:break
        require(first is not None and len(batch)==3,'three consecutive joint minutes pending')
        clock=Clock(*model.reference.head[42][:2])
        quotes=db.execute('select t,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size '
                          'from ticks where t between ? and ? order by t',(t0-1800000,t0)).fetchall()
        require(len(quotes)==18001,'incomplete T0 warm-up')
        for i,(t,ex,recv,ident,bid,bs,ask,az) in enumerate(quotes):
            require(t==t0-1800000+i*100 and None not in (ex,recv,ident,bid,bs,ask,az)
                    and ex<=recv<=t and t-ex<=2000,'invalid warm-up slot or quote time')
            mid=str((Decimal(bid)+Decimal(ask))/2)
            reconstructed=clock.tick(t,dict(exchange_ms=ex,receive_ms=recv,id=ident,bid=bid,
                                      bid_size=bs,ask=ask,ask_size=az,mid=mid))
        require(len(clock.minutes)==31 and reconstructed is not None and same(reconstructed,first['features']),
                'independent T0 clock differs')
        # A late pre-enrollment calculation still updates the causal filter. Replay
        # its stored emissions and check the posterior before accepting the next prior.
        if model.hmm.t==t0-60000:
            model.hmm.pi=np.matmul(model.hmm.q,model.hmm.transition)
        oracle=predict(model,reconstructed)
        require(same(oracle['posterior'],first['state']) and same(oracle['experts'],first['predictions']['FIX']['experts'])
                and same(oracle['weights'],first['predictions']['GATE']['weights']),'oracle state or expert mismatch')
        row=db.execute('select bid,ask from ticks where t=?',(t0+100,)).fetchone()
        require(row is not None,'missing next-slot evidence')
        next_mid=None if None in row else str((Decimal(row[0])+Decimal(row[1]))/2)
        for key in ROSTER:
            saved=first['predictions'][key]
            threshold=.20 if key in ('VOL','REG') else .15
            direction=oracle['directions'][key]
            call=0 if oracle['breakout']<threshold else 1 if direction>=.55 else -1 if direction<=.45 else 0
            require(saved['threshold']==threshold and abs(saved['breakout']-oracle['breakout'])<=1e-6 and
                    abs(direction-saved['direction'])<=1e-12 and saved['call']==call and
                    first['prepared_entry_intents']['five'][key]==call,'T0 oracle mismatch for '+key)
            account=Account(10000.)
            expected=account.step(t0,mid,call)+account.step(t0+100,next_mid)
            actual=[unpack(raw) for (raw,) in db.execute('select payload from events where account=? and '
                't in (?,?) order by t,ordinal',(json.dumps(['five',key],separators=(',',':')),t0,t0+100))]
            require(len(actual)==len(expected) and all(all(same(v,event[k]) for k,v in want.items())
                    for event,want in zip(actual,expected)), 'next-slot accounting mismatch for '+key)
        require(db.execute('pragma quick_check(cohort_plans)').fetchone()==('ok',),'cohort plan integrity failed')
    return dict(status='verified_simultaneous_paper_operation',writer_pid=new[0],writer_start_ticks=new[1],
                t0_ms=t0,minutes_ms=batch,decision_latency_ms=latencies,policy_records=15,initial_usdt_per_account=10000,
                warmup_slots=len(quotes),minute_endpoints=len(clock.minutes),oracle_policies=len(ROSTER),
                dashboard_message_delta=new[2]-old[2])
