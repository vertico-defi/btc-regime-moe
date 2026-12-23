"""Replay and account verification. No labels enter this module."""
import csv, gzip, os, time, uuid, zipfile
import numpy as np
from archives3c import BOUNDS, DAY, PINS, SEEDS, require, sha, digest, same, metrics
from inputs3c import OLD, ROOT, CORE, ident, obj, encode, write, call
from stats3c import policies, write_cell

TRADE=np.dtype([('index','i8'),('entry','i8'),('exit','i8'),('side','i1'),('reason','U7'),('ret','f8'),('gap_ms','i8')])
def terms(c,policy):
    require(policy in policies(),'unknown policy')
    arm,cut=policy.split('@')
    return arm,(c['native'] if cut=='native' else int(cut[1:])/100)
def old_path(f,s,arm): return OLD['b' if arm.endswith('j') else 'a']/'runs'/ident(f,s)/arm
def native(policy): return policy.split('@')[0] in CORE and policy.endswith('@native')
def old_id(c,f,s,arm):
    phase='b' if arm.endswith('j') else 'a'
    return digest(encode(dict(config_sha256=sha(OLD[phase]/'CONFIG_FROZEN.json'),key=[f,s,arm],stream_sha256=c['hashes'][phase],pilot=False,lo=c['lo'],hi=c['end'],guard_end=c['end'],cutoff=c['native'])))
def kwargs(c,arm,threshold,grid,exact,hi,pilot):
    n=np.searchsorted(c['t'],hi)
    return dict(pilot=pilot,lo=c['lo'],hi=hi,guard_end=c['end'],t=c['t'][:n],b=c['B'][:n],
                p=c['ps'][arm][:n],groups=c['group'][:n],grid=grid,cutoff=threshold,decimal_direction=exact)
def old_header(d,fingerprint):
    mark=obj(d/'COMMIT.json');r=obj(d/'COMPLETE.json')
    require(sha(d/'COMPLETE.json')==mark['account_sha256'] and sha(d/'decision_trace.npz')==r['trace_sha256']
            and r['complete'] and not r['pilot'] and fingerprint==r['frozen_sha256']==mark['input_hash'],'native account digest')
    return r
def prefix(c,arm,hi,r,tr):
    import engine
    d=old_path(1,42,arm)
    require(d.is_dir(),'missing pilot prefix '+arm)
    old=old_header(d,old_id(c,1,42,arm))
    with np.load(d/'decision_trace.npz',allow_pickle=False) as z:
        n=np.searchsorted(z['timestamp'],hi)
        for k in tr:require(np.array_equal(z[k][:n],tr[k]),'source prefix '+arm+' '+k)
    for k,j in [('events',0),('trades','entry_slot')]:
        require(engine.clean(r[k])==[v for v in old[k] if v[j]<hi//100],'prefix '+k)
    require(abs(r['equity']-old['utc_boundary_equity'][str(hi//DAY)])<=2e-10,'prefix wealth')
    for day,prior in zip(r['daily_returns'],old['daily_returns']):
        require(day['day']==prior['day'] and abs(day['return']-prior['return'])<=2e-10,'prefix day')
def run_new(dest,f,s,policy,c,grid,exact,hi,seal,pilot=False,interrupt=False):
    from phase3b_paths import run_account
    arm,threshold=terms(c,policy)
    binding=dict(study='phase3c',seal=seal,inputs=c['hashes'],key=[f,s,policy],threshold=threshold,pilot=pilot,bounds=[c['lo'],hi,c['end']])
    fingerprint=digest(encode(binding))
    args=kwargs(c,arm,threshold,grid,exact,hi,pilot)
    if (dest/'COMMIT.json').is_file():
        try:
            return run_account(dest,(f,s,policy),fingerprint,**args)
        except (ValueError,AssertionError,KeyError,EOFError,zipfile.BadZipFile):
            if ROOT.resolve() not in dest.resolve().parents:raise
            target=ROOT/'quarantine'/str(uuid.uuid4());target.parent.mkdir(exist_ok=True)
            os.replace(dest,target)
    return run_account(dest,(f,s,policy),fingerprint,interrupt_after_trace=interrupt,**args)
def pilot(c,grid_reader,exact,seal,log):
    import engine
    from phase3b_reader import read_phase3b
    start=time.monotonic()
    for days in range(7,(c['end']-c['lo'])//DAY+1):
        hi=c['lo']+days*DAY;out=ROOT/'pilot'/f'day{days}'
        grid=grid_reader(c['lo'],hi)
        passed={};lost=None
        for policy in policies():
            try:
                r,tr,receipt,_=run_new(out/policy,1,42,policy,c,grid,exact,hi,seal,True)
            except RuntimeError as err:
                if 'unresolved_position_or_order' not in str(err): raise
                log('pilot_extend',days=days,policy=policy);break
            if native(policy):prefix(c,policy.split('@')[0],hi,r,tr)
            if policy=='N@native':base=tr['order']
            if policy=='N@p20':
                diff=np.flatnonzero(base!=tr['order'])
                if len(diff):
                    i=int(diff[0])
                    require(.20>tr['B'][i]>=c['native'] and base[i] and not tr['order'][i],'unexpected first cutoff change')
                    lost={'index':i,'time_ms':int(tr['timestamp'][i]),'b':float(tr['B'][i])}
            passed[policy]=receipt
            log('pilot',days=days,policy=policy,completed=len(passed))
        if len(passed)==44:break
    else: raise RuntimeError('no valid common pilot endpoint')
    chosen='N@p20'
    test=out/('resume_'+uuid.uuid4().hex)
    try: run_new(test,1,42,chosen,c,grid,exact,hi,seal,True,True)
    except InterruptedError: pass
    else: raise ValueError('injected crash failed')
    require(not (test/'COMMIT.json').exists(),'interruption produced receipt')
    r,tr,_,_=run_new(test,1,42,chosen,c,grid,exact,hi,seal,True)
    ref,trace,_,cached=run_new(out/str(chosen),1,42,chosen,c,grid,exact,hi,seal,True)
    require(cached and all(np.array_equal(v,trace[k]) for k,v in tr.items()),'resume trace')
    for k in ('events','trades','minimum_equity','maximum_equity','equity','turnover','daily_returns'):
        require(r[k]==ref[k],'resume '+k)
    bad=obj(test/'COMMIT.json');bad['account_sha256']='0'*64;write(test/'COMMIT.json',bad)
    try:read_phase3b(test,(1,42,chosen),bad['input_hash'],**kwargs(c,'N',.20,grid,exact,hi,True))
    except ValueError as exc: require('account hash' in str(exc),'unexpected failure in corrupt copy')
    else:raise ValueError('corrupt result accepted')
    os.replace(test/'COMMIT.json',test/'REJECTED.json')
    return dict(status='pass',seal=seal,days=days,seconds=time.monotonic()-start,verified=passed,source_prefixes=6,
                first_difference=lost,recovery=True,corrupt_copy_rejected=True)
def prior_economics(f,s):
    records={}
    for phase,p in OLD.items():
        with (p/'review/annual_metrics.csv').open() as fp:
            for r in csv.DictReader(fp):
                if (int(r['fold']),int(r['seed']))==(f,s) and r['arm'] in PINS[phase][2]:records[r['arm']]=[r,[]]
        with gzip.open(p/'review/daily_returns.csv.gz','rt') as fp:
            for row in csv.DictReader(fp):
                if (int(row['fold']),int(row['seed']))==(f,s) and row['arm'] in PINS[phase][2]:records[row['arm']][1].append((int(row['day']),float(row['return'])))
    return records
def check_prior(r,ref):
    row,ds=ref
    require(sorted(ds)==[(q['day'],q['return']) for q in r['daily_returns']] or
            (sorted(x for x,y in ds)==[q['day'] for q in r['daily_returns']] and
             np.allclose([y for x,y in sorted(ds)],[q['return'] for q in r['daily_returns']],atol=2e-10,rtol=0)),'daily replication')
    same(dict(metrics(np.array([v['return'] for v in r['daily_returns']])),turnover=r['turnover'],
              trades=len(r['trades']),min_equity=r['minimum_equity'],max_equity=r['maximum_equity'],
              end_equity=r['equity'],max_drawdown_fine=r['maximum_drawdown']),row)
def compact(c,policy,r,tr):
    arm,threshold=terms(c,policy)
    t=c['t'];idx=np.searchsorted(t,np.asarray([x['entry_slot']*100-100 for x in r['trades']],dtype='i8'))
    trades=np.array([(int(i),int(v['entry_slot'])*100,int(v['exit_slot'])*100,int(v['side']),v['reason'],v['return'],int(v['unmarked_slots'])*100)
                    for i,v in zip(idx,r['trades'],strict=True)],dtype=TRADE)
    require(np.array_equal(trades['entry'],t[idx]+100),'entry linkage')
    return {'available':tr['flat_opportunity'],'calls':np.where((t+600200<c['end'])&(c['B']>=threshold),call(c['ps'][arm]),0).astype('i1'),
            'terminal':r['equity'],'trades':trades}
def production_cell(f,s,c,grid,exact,seal,log):
    from phase3a_reader import read_phase3a
    from phase3b_reader import read_phase3b
    d=ROOT/'cells'/ident(f,s);out={};allret=[];ext=[];original=prior_economics(f,s)
    for policy in policies():
        start=time.monotonic()
        arm,threshold=terms(c,policy)
        dest=d/'accounts'/policy
        used=native(policy) and old_path(f,s,arm).exists()
        if used:
            dest=old_path(f,s,arm)
            read=read_phase3b if arm.endswith('j') else read_phase3a
            r,tr,receipt=read(dest,(f,s,arm),old_id(c,f,s,arm),**kwargs(c,arm,threshold,grid,exact,c['end'],False))
            cached=True
        else:r,tr,receipt,cached=run_new(dest,f,s,policy,c,grid,exact,c['end'],seal)
        if native(policy):check_prior(r,original[arm])
        for err in ('terminal_abs_error','max_abs_decision_equity_error','fine_drawdown_abs_error'):
            require(receipt[err]<=2e-10,'independent '+err)
        record=dict(seal=seal,policy=policy,threshold=threshold,fold=f,seed=s,verified=receipt,receipt=sha(dest/'COMMIT.json'),
                    source='verified_reuse' if used else 'reconstruction' if native(policy) else 'new')
        write(d/'receipts'/(policy+'.json'),record)
        out[policy]=compact(c,policy,r,tr)
        allret.append([x['return'] for x in r['daily_returns']])
        ext.append([r[k] for k in ('minimum_equity','maximum_equity','equity','maximum_drawdown','turnover')])
        log('production',fold=f,seed=s,policy=policy,completed_in_cell=len(out),source=record['source'],cached=cached,seconds=time.monotonic()-start)
        del r,tr
    require(set(out)==set(policies()),'policy keys')
    write_cell(ROOT,f,s,np.array(allret),np.array(ext))
    return out
def investigate(f,s,c,accounts):
    import diagnostics3c,episodes3c
    from evaluation_labels import labels_for_purged
    t=c['t'];keep,obs,y=labels_for_purged(t,c['lo'],c['end'])
    require(np.array_equal(keep,t+600200<c['end']),'unexpected label mask')
    labels=np.full(len(t),-1,dtype=np.int8);labels[keep]=np.where(obs,y,-1)
    avail={};fills={};ret={};timeout={}
    for k,v in accounts.items():
        avail[k]=v['available'];tt=v['trades'];idx=tt['index']
        fills[k]=np.zeros(len(t),bool);fills[k][idx]=True
        ret[k]=np.full(len(t),np.nan);ret[k][idx]=tt['ret']
        timeout[k]=np.zeros(len(t),bool);timeout[k][idx]=tt['reason']=='timeout'
    dest=ROOT/'cells'/ident(f,s)/'diagnostics';dest.mkdir(parents=True,exist_ok=True)
    diagnostics3c.analyze(dest,t,c['B'],c['h'],c['banks'],c['weights'],c['ps'],c['native'],keep,labels,c['strata'],avail,fills,ret,timeout)
    episodes3c.analyze(dest,t,c['B'],c['native'],keep,labels,accounts,c['lo'],c['end'])
    return diagnostics3c.compare_prior(dest,f,s,OLD['a']/'review',OLD['b']/'review')

