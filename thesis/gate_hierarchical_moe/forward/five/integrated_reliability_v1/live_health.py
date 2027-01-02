"""Original production identity and scientific checks over two genuinely fresh SQLite snapshots."""
from contextlib import closing,contextmanager
import json,sqlite3,time,zlib
from pathlib import Path

@contextmanager
def fresh_transaction(opener,folder,rollback=False):
    end=time.monotonic()+25
    while time.monotonic()<end:
        with closing(opener(folder)) as db:
            db.execute('begin')
            row=db.execute('select t,exchange_ms,receive_ms from ticks order by t desc limit 1').fetchone()
            if row:
                t,x,r=row
                if rollback and x is None and r is None and 0<=time.time_ns()//1000000-t<=2000:
                    yield db
                    return
                if x is not None or r is not None:
                    if not (type(x) is int and type(r) is int and x<=r<=t<=time.time_ns()//1000000):
                        raise RuntimeError('invalid committed quote provenance')
                    if time.time_ns()//1000000-x<=2000:
                        yield db
                        return
        time.sleep(.1)
    raise RuntimeError('no genuinely fresh accounting snapshot')

def production(c,Readiness,recover,rollback=False):
    ready=Readiness()
    import guard4b
    import service_identity as si
    import successor_heartbeat
    from five_pilot_plan import evaluate
    from account import Account
    from production_views import open_database
    grant=c.Grant(c.AUTH)
    grant.allow('open_recovery')
    state=c.show(c.UNIT)
    c.require(state['ActiveState']=='active' and state['SubState']=='running' and not state['Job'] and
              state['NeedDaemonReload']=='no' and not state['DropInPaths'] and state['SendSIGKILL']=='no' and
              state['TimeoutStopUSec']=='infinity' and state['Restart']=='on-failure' and
              c.sha(Path(state['FragmentPath']))==grant.plan['supervisor_sha256'],'service authority differs')
    parent=int(state['MainPID'])
    with closing(sqlite3.connect((c.STATE/'transition.sqlite3').as_uri()+'?mode=ro',uri=True)) as ledger:
        ledger.execute('begin')
        c.require(ledger.execute('pragma quick_check').fetchall()==[('ok',)],'controller journal integrity')
        records={k:json.loads(v) for k,v in ledger.execute('select label,data from log order by seq')}
    c.require(records['plan']==grant.fingerprint and records['launch'] and 'rolled_back' not in records,
              'transition evidence changed')
    host=c.Production(ready,grant)
    host.units=c.Units(c.NAMES,grant.plan['units'],grant.allow)
    host.public_final=records['public_final']
    host.frozen()
    host.units.inactive('paper')
    child=[v for k,v in records.items() if k.startswith('child:')][-1]
    pid=child['pid']
    ident=guard4b.identity(pid)
    c.require(ident and ident['parent']==parent and ident['ticks']==child['start_ticks'] and
              si.matching_writers(c.ROOT,host.worker_command()[1:])==[pid] and
              all(si.owner_is_held(path,pid) for path in (c.FOLDER/'writer.lock',
                 c.FOLDER.parent/'single_writer.lock',c.LEGACY/'paper_state/writer.lock')) and
              c.sha(Path(child['receipt']))==child['digest'] and c.sha(Path(records['final']['receipt']))==
              records['final']['digest'] and child['binding']==records['final']['binding'],'exclusive writer or retirement evidence')
    budget=evaluate()
    c.require(budget['status']=='pilot_preflight_pass_pending_independent_review' and
              budget['free_bytes']>=budget['required_free_bytes'],'disk or scientific prerequisite failed')
    frames=[]
    for i in range(2):
        sample=ready.probe.read()
        c.require(not sample['warnings'] and sample['service_state']=='inactive' and sample['monitor_count']==0 and
                  set(sample['alerts'])<={'paper_process_unconfirmed','missing_or_stale_panel_stat'} and
                  sample['mem_available_kib']>=4*1024**2,'host prerequisites or resource headroom')
        c.require(successor_heartbeat.check(Path(child['panel']),pid,ident['ticks'],guard4b.identity),'worker heartbeat')
        c.require(all((c.FOLDER/n).is_file() and (c.FOLDER/n).resolve()==c.FOLDER/n
                      for n in ('paper.sqlite3-wal','paper.sqlite3-shm')), 'active journal sidecars unavailable')
        if not i:
            with closing(open_database(c.FOLDER)) as integrity:
                c.require(integrity.execute('pragma quick_check').fetchall()==[('ok',)],'journal integrity')
        with fresh_transaction(open_database,c.FOLDER,rollback) as db:
            at=time.time_ns()//1000000
            cp=json.loads(zlib.decompress(db.execute("select v from meta where k='checkpoint'").fetchone()[0]))
            recover.validate_cohort(db,cp)
            balances={json.loads(k)[1]:Account.from_dict(a).cash for k,a in cp["accounts"].items()}
            slot,exchange,receive=db.execute('select t,exchange_ms,receive_ms from ticks order by t desc limit 1').fetchone()
            sid,last=db.execute('select id,ended_ms from sessions order by rowid desc limit 1').fetchone()
            c.require(last is None and not cp['faulted'] and slot==cp['timestamp_ms'] and
                      ((rollback and exchange is receive is None and 0<=at-slot<=2000) or
                       (exchange is not None and receive is not None and exchange<=receive<=slot<=at and at-exchange<=2000)),
                      'stale journal or invalid quote')
            batch=[]
            for t,raw in db.execute('select t,payload from decisions order by t desc limit 3'):
                a=json.loads(zlib.decompress(raw))
                c.require(set(a['predictions'])=={'VOL','NET','FIX','GATE','REG'},'incomplete decision')
                batch.append([t,a['finished_ms']-t,a['risk_allowed']])
            frames.append(dict(sampled_ms=at,slot=slot,exchange=exchange,age_ms=at-exchange if exchange is not None else None,session=sid,decision=batch,
                               t0=cp['cohort_index']['five']['t0'],accounts=len(cp['accounts']),cash=balances))
        if not i:time.sleep(2.1)
    c.require(frames[1]['session']==frames[0]['session'] and frames[1]['slot']>frames[0]['slot'] and
              c.show(c.UNIT)['InvocationID']==state['InvocationID'],'worker changed across observations')
    timer=c.show('gate-five-recovery.timer')
    c.require(timer['ActiveState']=='active' and timer['UnitFileState']=='enabled','recovery timer unavailable')
    return grant,dict(invocation=state['InvocationID'],parent=parent,worker=pid,start_ticks=ident['ticks'],
                      journal_generation=c.FOLDER.name,frames=frames,required_bytes=budget['required_free_bytes'],
                      free_bytes=budget['free_bytes'],available_kib=sample['mem_available_kib'],
                      memory_psi=sample['memory_psi'],io_psi=sample['io_psi'],swap_pages=sample['swap_pages'],
                      parameter_count=len(grant.plan['frozen_parameters']),parameter_manifest=c.digest(grant.plan['frozen_parameters']),
                      source_count=len(grant.plan['sources']),predecessor_source_manifest=c.digest(grant.plan['sources']),
                      retirement_binding=records['final']['binding'])


