"""Read-only native replication. It does not purport to validate a single tick or order."""
import csv, gzip, hashlib, io, json, stat, zipfile
from pathlib import Path, PurePosixPath
import numpy as np

PINS = {
 'a':('phase3a_four_expert_review_small.zip','054f84ff02bda6ecf940f793ae46f9e08f74fa67822bfda4687b6242672cba2c',('F','A','N','S')),
 'b':('phase3b_joint_moe_review_small.zip','218e9e58518059617515bc91aa51a60b258087d2df83944f3bcc4866399c703b',('Aj','Nj'))}
PROTOCOL='f127eea50d6f25547ba405f8b2ee362bf44ee7d1be7ef91b877677a6489e6f0a'
BOUNDS=(1672531200000,1704067200000,1735689600000,1767225600000)
DAY=86400000
SEEDS=(42,43,44)
def require(cond,msg):
    if not cond: raise ValueError(msg)
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for buf in iter(lambda:f.read(2**20),b''): h.update(buf)
    return h.hexdigest()
def digest(s): return hashlib.sha256(s).hexdigest()
def rows(data): return list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
def check_zip(z):
    names=z.namelist()
    require(len(names)==len(set(names)) and all(not PurePosixPath(n).is_absolute() and '..' not in PurePosixPath(n).parts and '\\' not in n and not stat.S_ISLNK(z.getinfo(n).external_attr>>16) for n in names),'archive path')
    require(z.testzip() is None,'ZIP CRC')
    m=json.loads(z.read('MANIFEST.json'))
    require(len(m)==len(names)-1 and set(x['path'] for x in m)==set(names)-{'MANIFEST.json'},'manifest keys')
    for x in m:
        data=z.read(x['path'])
        require(digest(data)==x['sha256'] and len(data)==x['bytes'],'manifest '+x['path'])
    return len(m)
def authenticate(path,phase):
    name,pin,arms=PINS[phase]
    require(sha(path)==pin,'incorrect archive '+name)
    with zipfile.ZipFile(path) as z:
        count=check_zip(z)
        def obj(f): return json.loads(z.read(f))
        def chk(f,h): require(digest(z.read(f))==h,'provenance '+f)
        design=obj('DESIGN_FROZEN.json')
        config=obj('CONFIG_FROZEN.json')
        chk('PROTOCOL.md',design['protocol_sha256'])
        chk('review/preflight.json',design['preflight_sha256'])
        chk('DESIGN_FROZEN.json',config['design_sha256'])
        ev=obj('review/EVALUATION_COMMIT.json')
        require(ev['status']=='pass' and obj('review/production_complete.json')['status']=='pass','prior status')
        chk('CONFIG_FROZEN.json',ev['config_sha256'])
        omitted=[f for f in ev['sha256'] if 'review/'+f not in z.namelist()]
        require(omitted==['first_divergence.csv'],'unexpected evaluation omissions')
        for f,h in ev['sha256'].items():
            if f not in omitted: chk('review/'+f,h)
        for f,h in config['artifact_sha256'].items():
            if f in z.namelist(): chk(f,h)
        annual=rows(z.read('review/annual_metrics.csv'))
        linked=rows(z.read('review/linked_metrics.csv'))
        daily=rows(gzip.decompress(z.read('review/daily_returns.csv.gz')))
        require((len(annual),len(linked),len(daily))==(ev['annual_accounts'],ev['linked_accounts'],ev['daily_rows']),'prior key counts')
        return dict(phase=phase,zip_sha256=pin,members=count,config=ev['config_sha256'],evaluation_files=len(ev['sha256'])-len(omitted),local_only=omitted),annual,linked,daily,rows(z.read('review/paired.csv'))
def metrics(r):
    path=np.r_[1.,np.cumprod(1+r)]
    return dict(gross_return=path[-1]-1,sharpe=365**.5*r.mean()/r.std(ddof=1),
                max_drawdown_daily=np.max(1-path/np.maximum.accumulate(path)))
def same(got,row):
    for k,v in got.items():
        require(abs(float(row[k])-v)<=2e-10,'metric mismatch '+k)
def prior_counts(paths):
    """Pool within the original breakout-pass population. These are seed-minutes."""
    decisions={};exits={}
    for phase,path in paths.items():
        with zipfile.ZipFile(path) as z:
            r=rows(z.read('review/influence.csv'))
            for pair in (['N-A','N-F'] if phase=='a' else ['Nj-Aj']):
                sub=[x for x in r if x['subset']=='breakout_pass' and x['comparison']==pair]
                require(len(sub)==9 and len({(q['fold'],q['seed']) for q in sub})==9,'influence keys')
                for q in sub:
                    matrix=np.asarray([int(q[k]) for k in q if k.startswith(('N_-','N_0','N_1','left_-','left_0','left_1'))]).reshape(3,3)
                    require(matrix.sum()==int(q['origins']) and matrix.sum()-np.trace(matrix)==int(q['threshold_changes'])
                            and matrix[2,0]+matrix[0,2]==int(q['opposing_calls']),'call reconciliation')
                v={k:sum(int(q[k]) for q in sub) for k in ('origins','threshold_changes','opposing_calls')}
                decisions[pair]=dict(v,change_rate=v['threshold_changes']/v['origins'])
            r=rows(z.read('review/entry_groups.csv'))
            for arm in PINS[phase][2]:
                sub=[x for x in r if x['group']=='-1' and x['arm']==arm]
                require(len(sub)==9 and len({(q['fold'],q['seed']) for q in sub})==9,'exit keys')
                v={k:sum(int(q[k]) for q in sub) for k in ('fills','hit_count','timeout_count','gap_count','scheduled_minutes')}
                require(v['fills']==v['hit_count']+v['timeout_count']+v['gap_count'],'exit reconciliation')
                exits[arm]=dict(v,timeout_rate=v['timeout_count']/v['fills'],exposure=sum(float(q['held_seconds']) for q in sub)/(60*v['scheduled_minutes']))
    return dict(legacy_breakout_pass=decisions,exits=exits)
def native_audit(paths):
    allret={}; refs={}; info={}; summary={}; nrows=0
    for phase in ('a','b'):
        receipt,annual,linked,daily,paired=authenticate(paths[phase],phase)
        info[phase]=receipt
        for arm in PINS[phase][2]:
            group=[]
            for seed in SEEDS:
                def sel(q): return [r for r in q if r['arm']==arm and int(r['seed'])==seed]
                d=sorted(sel(daily),key=lambda r:int(r['day']))
                require([int(r['day']) for r in d]==list(range(BOUNDS[0]//DAY,BOUNDS[-1]//DAY)),'day keys')
                r=np.asarray([float(x['return']) for x in d])
                require(np.isfinite(r).all() and (r>-1).all(),'daily support')
                allret[arm,seed]=r
                nrows+=len(r)
                peak=wealth=1.;dd=turn=0.
                for i,(lo,hi) in enumerate(zip(BOUNDS,BOUNDS[1:]),1):
                    a,b=(lo-BOUNDS[0])//DAY,(hi-BOUNDS[0])//DAY
                    require(all(int(q['fold'])==i for q in d[a:b]),'fold mismatch')
                    row,=[q for q in sel(annual) if int(q['fold'])==i]
                    same(metrics(r[a:b]),row)
                    same({'end_equity':np.prod(1+r[a:b]),'turnover':int(row['trades'])*2},row)
                    dd=max(dd,float(row['max_drawdown_fine']),1-wealth*float(row['min_equity'])/peak)
                    peak=max(peak,wealth*float(row['max_equity']))
                    wealth*=float(row['end_equity'])
                    turn+=int(row['turnover'])
                out=dict(metrics(r),max_drawdown_fine=dd,turnover=turn)
                row,=sel(linked)
                same(out,row)
                group.append(out)
            summary[arm]={k:float(np.mean([x[k] for x in group])) for k in group[0]}
        for v in paired:
            if v['contrast']==('N-A' if phase=='a' else 'C01'): refs[phase,int(v['block_days'])]=v
    # Common start indices, with chronological year strata. No seed resampling.
    pairs=[('N','A'),('Nj','Aj')]
    values=np.stack([allret[arm,s] for pair in pairs for arm in pair for s in SEEDS],axis=1)
    def contrast(m):
        return (m.reshape(-1,2,2,3)[:,:,0,:]-m.reshape(-1,2,2,3)[:,:,1,:]).mean(-1)
    point=contrast(365**.5*values.mean(0)/values.std(0,ddof=1))[0]
    intervals=[]
    for L in (7,3,14):
        gen=np.random.default_rng(20261219)
        batches=[]
        for _ in range(50):
            parts=[]
            for off,n in [(0,365),(365,366),(731,365)]:
                idx=gen.integers(0,n-L+1,size=(100,(n+L-1)//L))
                parts.append(off+(idx[...,None]+np.arange(L)).reshape(100,-1)[:,:n])
            x=values[np.concatenate(parts,axis=1)]
            batches.append(contrast(365**.5*x.mean(1)/x.std(1,ddof=1)))
        dist=np.concatenate(batches)
        for j,(left,right) in enumerate(pairs):
            lo,hi=np.quantile(dist[:,j],[.025,.975])
            q=dict(estimate=float(point[j]),lower=float(lo),upper=float(hi),valid_draws=int(np.isfinite(dist[:,j]).sum()))
            same(q,refs['ab'[j],L])
            intervals.append(dict(contrast=left+'-'+right,block_days=L,**q))
    return dict(scope='Prior archive economics only. No account trace or grid validation and no new replay.',archives=info,annual_summaries=54,linked_summaries=len(allret),daily_rows=nrows,means=summary,paired=intervals,prior_aggregates=prior_counts(paths))
if __name__=='__main__':
    import sys
    print(json.dumps(native_audit(dict(zip(('a','b'),sys.argv[1:],strict=True))),indent=2,allow_nan=False))
