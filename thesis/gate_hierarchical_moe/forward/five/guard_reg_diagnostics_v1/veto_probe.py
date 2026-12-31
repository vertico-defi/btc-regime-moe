"""Authenticated local parent/child fixtures with isolated, first-failure instrumentation."""
from pathlib import Path
import copy
import hashlib
import json
import multiprocessing as mp
import os
import select
import socket
import sys
import tempfile
from types import ModuleType,SimpleNamespace

VETO='2a498cf1a597f9e3661e33e522c21c6723838185f18dd0801216c9ef1a596b7c'
def instrument(source):
    source=source.replace('value = self.read()',"""value = self.read()
        self.diag_delta = tuple(b-a for a,b in zip(self.previous,value))""")
    for indent in ('        ','                '):
        for clause,kind in [('except PeerClosed:', 'channel_eof'),('except (OSError, RuntimeError, ValueError, KeyError, TypeError):','exception')]:
            before='\n'+indent+clause+'\n'
            if before in source:
                replacement=clause[:-1]+' as exc:' if kind=='exception' else clause
                expr='str(exc)' if kind=='exception' else repr(kind)
                source=source.replace(before,'\n'+indent+replacement+'\n'+indent+'    diagnose(self,'+expr+')\n')
    source=source.replace('            self.failed = True\n        blocked',"""            diagnose(self,'quote_unavailable_or_stale')
            self.failed = True
        blocked""")
    source=source.replace('                    self.failed = True\n            if self.request',"""                    diagnose(self,'counter_changed_during_commit')
                    self.failed = True
            if self.request""").replace('except (OSError, RuntimeError, KeyError, ValueError, TypeError):\n            self.failed','except (OSError, RuntimeError, KeyError, ValueError, TypeError) as exc:\n            diagnose(self,str(exc))\n            self.failed')
    return source

def diagnose(f,reason):
    if hasattr(f,'first_failure'):return
    codes={'additional worker swap event':'additional_swap_event','malformed admission challenge':'malformed_message',
           'invalid admission request':'invalid_binding','channel_eof':'channel_eof','quote_unavailable_or_stale':'quote_unavailable_or_stale',
           'counter_changed_during_commit':'ambiguous_commit_order'}
    import time
    now=f.diag_clock[0] if hasattr(f,"diag_clock") else time.monotonic()*1000
    f.first_failure=dict(reason=codes.get(reason,'other_validation'),mono_ms=round(now),seq=f.seq,
                         phase='confirmed' if f.confirmed else 'pending' if f.event else 'idle',
                         page_delta=list(getattr(f,'diag_delta',(0,0))),
                         ack_age_ms=round(now-1000*f.seen_at) if f.confirmed else None,
                         event_or_renewal_age_ms=None if f.seen_at is None else round(now-1000*f.seen_at))
def module(base,marked):
    data=(base/'amendment/veto.py').read_bytes()
    assert hashlib.sha256(data).hexdigest()==VETO
    m=ModuleType('diagnostic_guard')
    m.diagnose=diagnose
    exec(compile(instrument(data.decode()) if marked else data,'isolated_veto.py','exec'),m.__dict__)
    if marked:
        shadow=(base/'recovery/shadow_swap.py').read_bytes()
        assert hashlib.sha256(shadow).hexdigest()=='16b8afc90397d8606caeefeb2971868a4d222fe8c61919d4fe859fea0d4251e4'
        policy=ModuleType('isolated_policy')
        sys.modules[policy.__name__]=policy
        src=shadow.decode().replace('obs.swap_out_bytes or not 0 <','note(self,obs.swap_out_bytes,"swap_out") or not 0 <').replace('self.last_pulse is not None and obs.seconds - self.last_pulse <= 10','note(self,self.last_pulse is not None and obs.seconds - self.last_pulse <= 10,"repeat_within_10s")')
        def note(obj,value,code):
            if value and not hasattr(obj,'first_reason'):obj.first_reason=code
            return value
        policy.note=note
        exec(compile(src,'isolated_policy.py','exec'),policy.__dict__)
        m.ShadowGuard=policy.ShadowGuard
    return m

def clock(m):
    t=[59900]
    m.time=SimpleNamespace(monotonic=lambda:t[0]/1000,monotonic_ns=lambda:t[0]*1000000,time_ns=lambda:t[0]*1000000)
    return t

def worker(m,fixture,sock,other,gate,pipe):
    other.close()
    with fixture.accounting() as (stub,_,__,model,accounts,unused):
        pages=[(500,10)]
        w=m.Worker(sock,stub.processor,gate.fileno(),lambda:pages[0])
        t=clock(m);w.diag_clock=t
        t[0]=60000
        w.tick(60000,dict(mid='100',exchange_ms=60000,receive_ms=60000),lambda:60002,False)
        pipe.send(w.identity)
        while True:
            req=pipe.recv()
            if req is None:break
            stamp,counters,kind,await_frame=req
            t[0]=stamp;pages[0]=counters
            if await_frame:assert select.select([sock],[],[],1)[0]
            q=None if kind=='no_quote' else dict(mid='100',exchange_ms=stamp,receive_ms=stamp,id=stamp,bid='99',ask='101',bid_size='2',ask_size='3')
            if kind=='inflight':model.hook=lambda:pages.__setitem__(0,(502,10))
            action,events=w.tick(stamp,q,lambda:stamp+2,True)
            model.hook=None
            # Verify committed event bodies. Hash normalized content without session ids or control identities.
            import zlib
            def safe(ev):return {k:v for k,v in ev.items() if k not in ('worker_session','swap_event','account','policy')}
            rows=w.processor.journal.db.execute('select payload from events where t=? order by account,ordinal',(stamp,)).fetchall()
            committed=[safe(json.loads(zlib.decompress(b))) for b, in rows]
            assert sorted(map(str,[e['event'] for e in events]))==sorted(e['event'] for e in committed)
            digest=hashlib.sha256(json.dumps(committed,sort_keys=True).encode()).hexdigest()
            pipe.send(dict(seq=w.seq,event_active=bool(w.event),pending=sum(bool(a.pending_side) for a in w.processor.engine.cohorts['five']['accounts'].values()),
                failed=w.failed,disconnected=w.disconnected,draining=w.processor.draining,confirmed=w.confirmed,
                risk=action['risk_allowed'] if action else None,
                action_digest=hashlib.sha256(json.dumps(action,sort_keys=True).encode()).hexdigest(),
                accounts_digest=hashlib.sha256(json.dumps({k:v.to_dict() for k,v in w.processor.engine.cohorts['five']['accounts'].items()},sort_keys=True).encode()).hexdigest(),
                events=[e['event'] for e in events],committed=digest,
                first=getattr(w,'first_failure',None)))
def exercise(base,case,marked):
    sys.path[:0]=[str(base/'amendment'),str(base/'recovery')]
    import test_veto as fixture
    m=module(base,marked)
    ctx=mp.get_context('fork');a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    pipe,child=ctx.Pipe()
    gate=tempfile.TemporaryFile()
    proc=ctx.Process(target=worker,args=(m,fixture,b,a,gate,child));proc.start();b.close();child.close()
    parent_reason=None;parent_details=None;result=[];t=clock(m)
    try:
        assert pipe.poll(5);pid,start,sid=pipe.recv()
        parent=m.Parent(a,pid,start,lambda:sid,gate.fileno())
        old=(500,10);new=(502,10)
        def step(tm,pg,k='quote',wait=False):
            t[0]=tm+60000;pipe.send((t[0],pg,k,wait))
        def rec():
            assert pipe.poll(3);result.append(pipe.recv())
        def obs(pg,alert=False):
            parent.observe(dict(warnings=[],alerts=['swap_activity'] if alert else [],swap_pages=pg,
                       mem_available_kib=6*1024**2,memory_psi=[0,0],io_psi=[0,0]),[],t[0]/1000,True)
            if parent.receipt:parent.recorded()
        # The fixture has already posted slot 59900. Prime this worker before a decision.
        t[0]=119900;obs(old)
        step(60000,old,'inflight' if case=='inflight' else 'quote');rec()
        if case in ('unconfirmed','split','no_quote','invalid','eof','pending'):
            first=(501,10) if case=='split' else new
            if case=='invalid':m.send_frame(a,{'invalid':True})
            if case=='eof':a.close()
            step(60100,first,'no_quote' if case=='no_quote' else 'quote');rec()
            step(60200,new);rec()
        elif case=='inflight':
            assert result[-1]['risk'] is False and not result[-1]['events'] and result[-1]['event_active']
        elif case=='swap_out':
            t[0]=120100;obs((500,11),True)
        else:
            for j,tm in enumerate([60100,62100,64100,66100,68100]):
                step(tm,new,wait=True)
                if case=='stale_ack' and j==0:
                    before=t[0]*1000000;calls=iter([before,before+451000000])
                    m.time.monotonic_ns=lambda:next(calls)
                obs(new,j==0);rec()
                if case=='repeat' and j==0:
                    t[0]=120200;obs((503,10),True)
            if case=='release':
                step(68200,new);rec()
                assert not result[-1]['event_active']
    except (m.ResourceDrain,RuntimeError) as ex:
        parent_reason={'resource policy requires drain':'resource_policy','stale or unbound admission acknowledgement':'stale_acknowledgement'}.get(str(ex))
        assert parent_reason and case in ('repeat','swap_out','stale_ack'),str(ex)
        if case=='stale_ack':rec()
        parent_details=dict(seq=parent.seq,mono_ms=t[0]+(451 if case=='stale_ack' else 0),phase='probation' if parent.policy.probation else 'established',
                            ack_age_ms=451 if case=='stale_ack' else None,
                            page_delta={'repeat':[1,0],'swap_out':[0,1],'stale_ack':[2,0]}[case],drain=True)
    finally:
        pipe.send(None);proc.join(4);a.close();gate.close();pipe.close()
        assert proc.exitcode==0
    return result,parent_reason,parent_details,getattr(parent.policy,'first_reason',None)

def main(base):
    cases={}
    for c in ('unconfirmed','split','no_quote','invalid','pending','release','repeat','stale_ack','eof','swap_out','inflight'):
        orig,reason0,p0,_=exercise(base,c,False)
        changed,reason,p1,policy_check=exercise(base,c,True)
        assert reason==reason0 and p0==p1
        assert [{k:v for k,v in x.items() if k!='first'} for x in orig]==[{k:v for k,v in x.items() if k!='first'} for x in changed]
        failed=next((x for x in changed if x['failed']),None)
        cases[c]=dict(worker_first=failed['first'] if failed else None,parent_reason=reason,parent_first=p1,first_policy_predicate=policy_check,
                      failed=bool(failed),disconnected=bool(failed and failed['disconnected']),
                      drain=bool(reason or failed),ticks=len(changed),events_equal=True,
                      cancelled=sum(x['events'].count('cancel_entry') for x in changed))
    for k,code in [('split','additional_swap_event'),('no_quote','quote_unavailable_or_stale'),('invalid','malformed_message'),('eof','channel_eof')]:
        assert cases[k]['worker_first']['reason']==code and cases[k]['disconnected']==(k=='eof')
    assert all(not cases[k]['drain'] for k in ('unconfirmed','release','pending','inflight'))
    assert cases['pending']['cancelled']==5 and cases['unconfirmed']['cancelled']==5
    assert cases['repeat']['parent_reason']==cases['swap_out']['parent_reason']=='resource_policy'
    assert cases['repeat']['first_policy_predicate']=='repeat_within_10s' and cases['swap_out']['first_policy_predicate']=='swap_out'
    assert cases['stale_ack']['parent_reason']=='stale_acknowledgement'
    import test_veto as fixture
    for marked in (False,True):
        fixture.veto=module(base,marked)
        suite=fixture.Accounting()
        suite.test_event_during_pending_fill()
        suite.test_exposed_accounts_exit_under_veto()
        suite.test_irreversible_commit_overlap_fails_closed()
    cases['supplemental']={'pending_fill_race':'canceled','exposed_exit':'five normal exits','commit_overlap':'committed and drained','verified_both_versions':True}
    return cases
if __name__=='__main__':print(json.dumps(main(Path(sys.argv[1]).resolve()),indent=2))
