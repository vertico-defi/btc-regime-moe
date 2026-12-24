"""One-way dependencies: prior E streams -> prior-quarter matching -> evaluation masks -> accounts."""
from datetime import datetime,timezone
import io,time,zipfile,os
import numpy as np
from inputs3d import (EX,ROOT,KIT,OLD,BOUNDS,SEEDS,CORE,DAY,cell,obj,encode,write,require,ident,digest,sha,check)
from archives3d import check_zip
from store3d import task,valid,frozen,receipt,recovery_test
import value3d as value
import replay3d as sim
import stats3d as stats
import diagnostics3d as diag

C=EX/'gate_hierarchical_moe_phase3c_20261223T181655Z'
ZIP=C/'phase3c_diagnostics_review_small.zip'
PIN='9f5aa9d195c698f1a672f71b8df71893946d40b602450b6ddb2bf402eb051eae'
RECEIPTS={'science':'688f7c3d07bdf76b8e91020f4d8eab18e6ae45de7730492a60e58d0e342e825d',
 'archive':'2d4ee290afa4db1d5bc7da3223215e5069fe4e4c094ad1a45c663c94928b5873',
 'github':'e8fe10374f1f3dbf068ff33a1f0c0bcff4f4a47f2582ea3ddf98f7fff3ecc4eb'}
FOLDS=(2,3)
CELLS=[ident(f,s) for f in FOLDS for s in SEEDS]
def preflight():
    marker=obj(C/'PHASE3C_COMPLETE.json')
    require(marker['status']=='PHASE3C_COMPLETE','3C status')
    for key,path in zip(RECEIPTS,('SCIENCE_COMPLETE','ARCHIVE_VERIFIED','GITHUB_VERIFIED')):
        require(marker[key]==RECEIPTS[key],'wrong 3C pointer')
        check(C/(path+'.json'),marker[key])
    science=obj(C/'SCIENCE_COMPLETE.json')
    check(ZIP,PIN)
    require(obj(C/'ARCHIVE_VERIFIED.json')['sha256']==PIN and science['status']=='pass','archive or science')
    for k,h in science['files'].items():
        require((C/k).resolve().is_relative_to(C.resolve()),'3C scope')
        check(C/k,h)
    with zipfile.ZipFile(ZIP) as z:
        require(check_zip(z)==237,'3C payload count')
        for k in ('DESIGN_FROZEN.json','CONFIG_FROZEN.json'):
            check(C/k,digest(z.read(k)))
        return obj(C/'DESIGN_FROZEN.json')['cells']

def restrict(c,lo,end):
    require(c['lo']<=lo<end<=c['end']<=BOUNDS[-1],'clock scope')
    i,j=np.searchsorted(c['t'],[lo,end])
    require(j>i,'empty input clock')
    return dict(lo=lo,end=end,t=c['t'][i:j].copy(),B=c['B'][i:j].copy(),
                ps={a:p[i:j].copy() for a,p in c['ps'].items()},native=c['native'],hashes=c['hashes'])

def labels(c,reader,exact,need,base,key,log,recover=False):
    """Persist only disjoint chunks. Every chunk's price reader is bounded at the split."""
    lo,end=c['lo'],c['end']
    require(need.dtype==bool and not (need & (c['t']+600200>=end)).any(),'overlap at boundary')
    grid=reader(lo,end)
    chunk=32768
    out={}
    for i in range(0,len(need),chunk):
        sl=slice(i,i+chunk)
        sub=dict(c,t=c['t'][sl],B=c['B'][sl],ps={a:v[sl] for a,v in c['ps'].items()})
        spec=[key,lo,end,i,c['hashes'],digest(need[sl].tobytes())]
        part=task(base/(str(i)+'.npz'),spec,lambda:sim.hypothetical(sub,grid,exact,lo,end,need[sl],sample=0))
        if recover and i==0:recovery_test(base/'recovery','labels.npz',part)
        for k,a in part.items():
            require(a.shape==need[sl].shape,'candidate chunk shape')
            if k not in out:out[k]=np.empty(len(need),dtype=a.dtype)
            out[k][sl]=a
        log('label_chunk',unit=base.name,done=min(i+chunk,len(need)),total=len(need))
    n=sim.verify_sample(c,grid,exact,lo,end,need,out,sample=256)
    require(n>=256,'insufficient direct path checks')
    require(np.array_equal(out['reason']!='skip',need),'candidate mask changed')
    return out

def october(f):
    return int(datetime(f+2021,10,1,tzinfo=timezone.utc).timestamp()*1000)

def fit_model(f,s,reader,exact,seal,log,pilot=False):
    key=ident(f,s)
    path=ROOT/'models'/(key+'.json')
    start=october(f)
    spec=[seal,'entry-model',f,s,start,BOUNDS[f-1]]
    def compute():
        xs=[];ys=[];parts=[];source={}
        for ff in range(1,f):
            full=cell(ff,s)
            stop=min(start,full['end'])
            c=restrict(full,full['lo'],stop)
            source[ident(ff,s)]=c['hashes']['a']
            need=(value.side(c['ps']['F'])!=0)&(c['t']+600200<stop)
            h=labels(c,reader,exact,need,ROOT/'targets'/key/('train'+str(ff)),spec,log,pilot)
            x,y,last,discard=value.training(c,h,stop)
            require(last<stop and len(y)+discard==int(need.sum()),'training availability')
            xs.append(x);ys.append(y)
            parts.append(dict(fold=ff,start=c['lo'],end=stop,n=len(y),unsettled=discard,latest_settlement=last,
                       checked=int(h['checked'].sum()),support=diag.support(c,h,c['ps']['F'],need)))
            del c,h
        m=value.fit(np.vstack(xs),np.concatenate(ys))
        m.update(year=f+2022,seed=s,training=parts,fit_end=start,streams=source)
        log('payoff_fitted',cell=key,rows=m['n'])
        c=restrict(full,start,BOUNDS[f-1])
        need=(value.side(c['ps']['N'])!=0)&(c['B']>=c['native'])&(c['t']+600200<c['end'])
        h=labels(c,reader,exact,need,ROOT/'targets'/key/'match',spec,log)
        v=value.score(c['B'],c['ps']['N'],m)
        m.update(value.match(c,h,v,sim.scan))
        m.update(match_end=c['end'],match_support=diag.support(c,h,c['ps']['N'],need,v),match_checked=int(h['checked'].sum()))
        ref={}
        for rule,cut in [('value',None),('matched',m['cutoff']),('matched',0.),('matched',.2),('matched',.5)]:
            calls=value.screen(c,'N',rule,v,cut)
            k=rule+str(cut)
            if k in ref:continue
            log('match_check',cell=key,rule=k)
            a=sim.account(c,reader,exact,c['lo'],c['end'],calls,arm='N')
            sim.verify_orders(c,a,h)
            n=len(a['trades'])
            expected=m['target'] if rule=='value' else (m['counts'][round(cut*200)] if cut is not None else 0)
            require(n==expected,'matching count mismatch')
            ref[k]=n
        m['match_parity']=ref
        if pilot:recovery_test(ROOT/'pilot'/'recovery','model.json',m)
        return m
    m=task(path,spec,compute)
    verify_model(m,f,s)
    log('model_ready',cell=key,rows=m['n'],matched=m['attained'],target=m['target'])
    return m

def verify_model(m,f,s):
    value.verify_fit(m);value.validate_match(m)
    require((m['year'],m['seed'],m['fit_end'],m['match_end'])==(f+2022,s,october(f),BOUNDS[f-1]),'model clock')
    require([a['fold'] for a in m['training']]==list(range(1,f)) and sum(a['n'] for a in m['training'])==m['n'],'fit support')
    for a in m['training']:
        require(a['latest_settlement']<a['end']==min(october(f),BOUNDS[a['fold']]) and a['checked']>=256,'unverified fit')
    require(m['match_checked']>=256 and m['match_parity']['valueNone']==m['target'] and
            m['match_parity']['matched'+str(m['cutoff'])]==m['attained'],'unverified frequency control')

def decide(c,m):
    scores={a:value.score(c['B'],c['ps'][a],m) for a in CORE}
    masks={}
    for key in stats.policies():
        a,r=key.split('@')
        masks[key]=value.screen(c,a,r,scores[a],m['cutoff'])
    return scores,masks

def control_path(f,s,policy,allow_missing=False):
    arm,r=policy.split('@')
    if r not in ('native','p20'):return None
    key=ident(f,s)
    p=C/'cells'/key
    rel='receipts/'+policy+'.json'
    check(p/rel,obj(p/'CELL.json')['files'][rel])
    old=obj(p/rel)
    require((old['fold'],old['seed'],old['policy'])==(f,s,policy),'3C reference identity')
    d=(OLD['a']/'runs'/key/arm if old['source']=='verified_reuse' else p/'accounts'/policy)
    if allow_missing and not d.exists():return None
    check(d/'COMMIT.json',old['receipt'])
    return d

def check_controls(f,s,accounts,days=None):
    key=ident(f,s)
    with zipfile.ZipFile(ZIP) as z, np.load(io.BytesIO(z.read('cells/'+key+'/economics.npz')),allow_pickle=False) as data:
        require(int(data['year'])==f+2022 and int(data['seed'])==s,'3C reference cell')
        for a in CORE:
            for r in ('native','p20'):
                p=a+'@'+r;i=list(data['policies']).index(p)
                d=accounts[p]
                ref=data['returns'][i,:days]
                require(data['valid'][i,:days].all() and len(ref)==len(d['daily']),'3C dates')
                np.testing.assert_allclose(d['daily'],ref,rtol=0,atol=2e-10)
                if days is None: np.testing.assert_allclose(d['extrema'],data['extrema'][i],rtol=0,atol=2e-10)

def make_account(c,reader,exact,policy,calls,end,control):
    a=sim.account(c,reader,exact,c['lo'],end,calls,guard_end=c['end'],control=control,arm=policy.split('@')[0])
    for k in ('calls','orders','available','terminal','daily','extrema','trades'):
        require(k in a,'missing '+k)
    return {k:np.asarray(v) for k,v in a.items() if not np.asarray(v).dtype.hasobject}

def pilot(reader,exact,seal,log):
    began=time.monotonic()
    m=fit_model(2,42,reader,exact,seal,log,True)
    c=cell(2,42)
    _,masks=decide(c,m)
    frozen(ROOT/'pilot'/'mask_hashes.json',{k:digest(x.tobytes()) for k,x in masks.items()})
    start=time.monotonic()
    for days in range(7,367):
        hi=c['lo']+DAY*days
        base=ROOT/'pilot'/('days'+str(days))
        accounts={}
        try:
            for policy,v in masks.items():
                ref=control_path(2,42,policy)
                path=base/(policy+'.npz')
                k=[seal,'pilot',hi,policy,digest(v.tobytes()),digest(encode(m))]
                a=task(path,k,lambda:make_account(c,reader,exact,policy,v,hi,ref))
                accounts[policy]=a
                log('pilot_account',days=days,policy=policy)
            check_controls(2,42,accounts,days)
        except RuntimeError as err:
            if 'unresolved_position_or_order' not in str(err):raise
            log('pilot_extend',days=days)
            continue
        break
    else: raise ValueError('no complete pilot')
    elapsed=time.monotonic()-start
    again=make_account(c,reader,exact,'N@value',masks['N@value'],hi,None)
    for k,v in again.items():np.testing.assert_array_equal(v,accounts['N@value'][k])
    recovery_test(ROOT/'pilot'/'recovery','account.npz',again)
    return dict(status='pass',seal=seal,days=days,verified=sorted(accounts),source_prefixes=6,recovery=True,
        corrupt_copy_rejected=True,model=digest(encode(m)),pilot_replays_s=elapsed,seconds=time.monotonic()-began,
        file_bytes=sum(p.stat().st_size for p in base.glob('*.npz')),
        account_hashes={k:sha(base/(k+'.npz')) for k in accounts})

def cell_files(folder):
    paths=[folder/'economics.npz',folder/'private_trace.npz',*folder.glob('diagnostics/*.csv'),
           *folder.glob('private_episodes/*.csv.gz'),*folder.glob('accounts/*'),folder/'DECISIONS.json']
    return {p.relative_to(folder).as_posix():sha(p) for p in paths if not p.name.endswith('.partial')}

def check_cell(base,key,seal):
    v=obj(base/'CELL.json')
    require(v['key']==key and v['seal']==seal and v['files']==cell_files(base) and v['checked']>=256,'cell evidence '+key)
    require(set(v['controls'])=={p for p in stats.policies() if p.endswith(('@native','@p20'))},'control set')
    require({p.stem for p in (base/'accounts').glob('*.npz')}==set(stats.policies()),'policy set')
    diag.verify(base/'diagnostics')

def produce(f,s,m,reader,exact,seal,log):
    key=ident(f,s); base=ROOT/'cells'/key
    if (base/'CELL.json').exists():
        check_cell(base,key,seal)
        log('cell_reverified',cell=key)
        return
    c=cell(f,s)
    scores,masks=decide(c,m)
    decisions=frozen(base/'DECISIONS.json',dict(seal=seal,cell=key,model=digest(encode(m)),stream=c['hashes'],
        masks={k:digest(v.tobytes()) for k,v in masks.items()}))
    controls={};accounts={}
    for p,v in masks.items():
        started=time.monotonic()
        ctrl=control_path(f,s,p,allow_missing=True)
        if p.endswith(('@native','@p20')):controls[p]='trace_checked' if ctrl else 'independently_reconstructed'
        path=base/'accounts'/(p+'.npz')
        spec=[seal,decisions,p,sha(ctrl/'COMMIT.json') if ctrl else None]
        cached=valid(path,spec)
        a=task(path,spec,lambda:make_account(c,reader,exact,p,v,c['end'],ctrl))
        a['terminal']=float(a['terminal'])
        accounts[p]=a
        require(np.array_equal(a['calls'],v),'stored calls differ')
        log('production',cell=key,policy=p,cached=cached,seconds=time.monotonic()-started)
    check_controls(f,s,accounts)
    # No evaluation outcome labels entered the frozen decision masks or simulator.
    need=np.logical_or.reduce([masks[a+'@native']!=0 for a in CORE])
    h=labels(c,reader,exact,need,ROOT/'targets'/key/'evaluation',decisions,log)
    for a in accounts.values():sim.verify_orders(c,a,h)
    from evaluation_labels import labels_for_purged
    keep,obs,target=labels_for_purged(c['t'],c['lo'],c['end'])
    require(np.array_equal(keep,c['t']+600200<c['end']),'old purge mask')
    c['labels']=np.full(len(c['t']),-1,dtype='i1')
    c['labels'][keep]=np.where(obs,target,-1)
    diag.analyze(base/'diagnostics',c,accounts,h,m,scores)
    diag.verify(base/'diagnostics')
    stats.write_cell(ROOT,f,s,np.stack([a['daily'] for a in accounts.values()]),np.stack([a['extrema'] for a in accounts.values()]))
    frozen(base/'CELL.json',dict(key=key,seal=seal,controls=controls,files=cell_files(base),checked=int(h['checked'].sum())))
    check_cell(base,key,seal)
    log('cell_complete',cell=key)
