"""Read the pinned study roots. Never invoke a previous launcher or a training loop."""
import csv, json, os, sys, zipfile
from pathlib import Path
import numpy as np
from archives3c import BOUNDS, DAY, PINS, PROTOCOL, SEEDS, authenticate, digest, require, sha

RUN='gate_hierarchical_moe_phase3c_20261223T181655Z'
EX=Path.home()/'TradingUni'/'experiments'
ROOT=EX/RUN
KIT=Path(__file__).resolve().parents[1]
P1=EX/'gate_hierarchical_moe'
P2=EX/'gate_hierarchical_moe_phase2_20261221T095433Z'
OLD={'a':EX/'gate_hierarchical_moe_phase3a_20261221T222741Z',
     'b':EX/'gate_hierarchical_moe_phase3b_20261222T220651Z'}
ZIPS={k:v/PINS[k][0] for k,v in OLD.items()}
N=(516535,506530,522725)
FEATURES=P2/'data/development_features.npz'
FEATURE_SHA='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff'
CORE=('F','A','N','S','Aj','Nj')
def obj(p): return json.loads(p.read_bytes())
def encode(v): return json.dumps(v,allow_nan=False,sort_keys=True,separators=(',',':')).encode()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(p.name+'.tmp')
    with tmp.open('wb') as f:
        f.write(encode(v)+b'\n');f.flush();os.fsync(f.fileno())
    os.replace(tmp,p)
    fd=os.open(p.parent,os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)
def check(path,h): require(sha(path)==h,'changed input '+path.name)
def code_hashes():
    return {p.relative_to(KIT).as_posix():sha(p) for p in sorted((KIT/'src').glob('*.py'))}
def ident(f,s): return f'fold{f}_seed{s}'
def sources():
    require(__debug__,'do not use -O')
    require(ROOT.is_dir() and ROOT.resolve().parent==EX.resolve() and not ROOT.is_symlink(),'existing isolated workspace required')
    check(KIT/'Gate_MoE_Phase3C_Codex.md',PROTOCOL)
    copies=[q for q in [ROOT/'Gate_MoE_Phase3C_Codex.md',ROOT/'PROTOCOL.md',Path.home()/'Downloads'/'Gate_MoE_Phase3C_Codex.md'] if q.is_file()]
    require(any(sha(p)==PROTOCOL for p in copies),'local protocol must match')
    # Import only known non-launcher helpers whose bytes match the authenticated packages.
    files={'a':'phase3a_reader','b':'engine simulator verify phase3b_grid phase3b_reader phase3b_paths phase3b_replay_adapter fit_core mixture training_data clock inputs_f_reference preflight evaluation_labels'}
    for phase,p in OLD.items():
        authenticate(ZIPS[phase],phase)
        with zipfile.ZipFile(ZIPS[phase]) as z:
            for n in files[phase].split():
                rel='code/'+n+'.py'
                check(p/rel,digest(z.read(rel)))
            for rel in ['DESIGN_FROZEN.json','CONFIG_FROZEN.json','review/preflight.json','review/EVALUATION_COMMIT.json','PROTOCOL.md','review/pilot_check.json','AMENDMENTS.md']+(['review/code_repair.json'] if phase=='b' else []):
                check(p/rel,digest(z.read(rel)))
            for rel,h in obj(p/'review/EVALUATION_COMMIT.json')['sha256'].items(): check(p/'review'/rel,h)
            check(p/'review/pilot_check.json',obj(p/'CONFIG_FROZEN.json')['pilot_sha256'])
    check(P2/'CONFIG_FROZEN.json','dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5')
    check(P2/'HEAD_FIT_CONFIG.json',obj(P2/'CONFIG_FROZEN.json')['artifact_sha256']['HEAD_FIT_CONFIG.json'])
    check(P1/'split_manifest.json','cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f')
    check(FEATURES,FEATURE_SHA)
    sys.path[:0]=[str(OLD[k]/'code') for k in ('b','a')]
    # Phase 3B carries a reference copy with the same module name. Load the
    # authenticated Phase 3A reader explicitly before dependent imports.
    import importlib.util
    reader_path=OLD['a']/'code'/'phase3a_reader.py'
    if 'phase3a_reader' not in sys.modules:
        spec=importlib.util.spec_from_file_location('phase3a_reader',reader_path)
        module=importlib.util.module_from_spec(spec);sys.modules['phase3a_reader']=module
        spec.loader.exec_module(module)
    import phase3b_grid, phase3a_reader, phase3b_reader, phase3b_paths, evaluation_labels, training_data, torch
    torch.set_num_threads(1)
    for phase,names in files.items():
        for name in names.split():
            if name in sys.modules:
                require(Path(sys.modules[name].__file__).resolve()==(OLD[phase]/'code'/(name+'.py')).resolve(), 'wrong module '+name)
    return phase3b_grid
def load_file(p,fields):
    with np.load(p,allow_pickle=False) as z: return {k:z[k] for k in fields}
def cell(f,s):
    require(f in (1,2,3) and s in SEEDS,'bad fold or seed')
    key=ident(f,s);lo,end=BOUNDS[f-1:f+1]
    trans=P1/f'runs/phase1/{key}/transforms.json'
    check(trans,obj(P2/'HEAD_FIT_CONFIG.json')['dependencies']['transform_hashes'][key])
    tf=obj(trans);native=float(tf['training_hit_prevalence'])
    arrays={};hashes={};cfg={}
    fields={'a':'P weight_A weight_N p_F p_A p_N p_S','b':'P0 weight_Aj weight_Nj P_Aj P_Nj p_Aj p_Nj p_Ff p_Sf'}
    for phase,p in OLD.items():
        c=obj(p/'CONFIG_FROZEN.json')['artifact_sha256'];cfg[phase]=c
        rel='data/'+key+'_E'
        for ext in ('.npz','_COMMIT.json'):check(p/(rel+ext),c[rel+ext])
        meta=obj(p/(rel+'_COMMIT.json'))
        require((meta['fold'],meta['seed'],meta['rows'])==(f,s,N[f-1]) and meta['sha256']==c[rel+'.npz'] and meta['E_labels_accessed'] is False,'stream provenance')
        require(meta['fixed_control_streams_exact'] if phase=='b' else (meta['U_exact_reuse'] and meta['breakout_exact_reuse']),'source parity')
        ref,=[r for r in obj(p/'review/preflight.json')['streams'] if (r['fold'],r['seed'])==(f,s)]
        require(ref['cutoff']==native and ref['E_rows']==N[f-1] and 0<native<1,'native threshold')
        hashes[phase]=meta['sha256']
        arrays[phase]=load_file(p/(rel+'.npz'),('timestamp h B group p_U '+fields[phase]).split())
    a,b=arrays['a'],arrays['b']
    for k in ('timestamp','B','group','h','p_U'):require(np.array_equal(a[k],b[k]),'clock or score mismatch '+k)
    for x,y in [('P','P0'),('p_F','p_Ff'),('p_S','p_Sf')]:require(np.array_equal(a[x],b[y]),'bank identity '+x)
    t=a['timestamp'];n=len(t);B=a['B'].astype(float);h=a['h']
    require(t.dtype==np.int64 and t.shape==(N[f-1],) and np.all(np.diff(t)>0) and np.all(t%60000==0) and lo<=t[0]<=t[-1]<end,'clock')
    require(h.shape==(n,5) and np.isfinite(h).all() and np.isin(h[:,3:],(0,1)).all(),'gate features')
    require(B.shape==(n,) and ((0<=B)&(B<=1)).all(),'b')
    banks={'P':a['P'],'P_Aj':b['P_Aj'],'P_Nj':b['P_Nj']}
    weights={k:(b if k.endswith('j') else a)['weight_'+k] for k in ('A','N','Aj','Nj')}
    ps={k:(b if k.endswith('j') else a)['p_'+k] for k in CORE}
    for k in ('Aj','Nj'):ps[k+'_eq']=banks['P_'+k].mean(axis=1)
    require(np.array_equal(a['group'],(a['P']>.5).sum(axis=1)),'incorrect votes')
    for Q in list(banks.values())+list(weights.values()):
        require(Q.shape==(n,4) and ((Q>=0)&(Q<=1)).all(),'invalid probabilities or weights')
    for arm,p in ps.items():
        require(p.shape==(n,) and ((0<=p)&(p<=1)).all() and np.max(np.abs(B*p+B*(1-p)+1-B-1))<1e-12,'probability simplex')
        if arm=='S':continue
        bank=banks['P_'+arm[:2]] if arm[:2] in ('Aj','Nj') else banks['P']
        w=weights.get(arm)
        if w is not None:require(np.max(np.abs(w.sum(1)-1))<=1e-12,'weight sum')
        m=(bank*w).sum(1) if w is not None else bank.mean(1)
        require(np.max(np.abs(m-p))<=1e-12 and np.array_equal(call(m),call(p)),'mixture or decision parity')
    check(FEATURES,FEATURE_SHA)
    raw=load_file(FEATURES,['timestamp','log_v','T','Z','J','R','I','D'])
    pos=np.searchsorted(raw['timestamp'],t)
    require(np.array_equal(raw['timestamp'][pos],t),'feature clock')
    raw={k:v[pos] for k,v in raw.items() if k!='timestamp'}
    c=np.column_stack([raw['log_v'],abs(raw['T']),abs(raw['Z'])])
    test_h=np.column_stack([(c-np.asarray(tf['mean']))/np.maximum(np.asarray(tf['std']),1e-8),raw['I'],raw['D']])
    require(np.max(np.abs(test_h-h))<=1e-12,'context disagreement')
    from training_data import apply_scaler
    sc=f'models/fold{f}_scaler.json';check(OLD['a']/sc,cfg['a'][sc])
    x=apply_scaler(np.column_stack([raw[k] for k in ('T','Z','J','R')]+[h]),obj(OLD['a']/sc))
    parity(f,s,x,h,cfg,banks,weights,ps)
    with (OLD['b']/'review/context.csv').open() as stream:
        r=next(r for r in csv.DictReader(stream) if r['period']=='E' and int(r['fold'])==f and int(r['seed'])==s)
    strata={}
    for name,v in [('vol',raw['log_v'])]+[(f'h{j}',h[:,j]) for j in range(3)]:
        edges=[float(r[f'{name}_edge_{j}']) for j in (1,2)]
        strata[name+'_tertile']=np.searchsorted(edges,v,side='right')
    return dict(t=t,B=B,h=h,raw=raw,x=x,banks=banks,weights=weights,ps=ps,native=native,group=a['group'],strata=strata,hashes=hashes,lo=lo,end=end)
def call(p): return (p>=.55).astype(np.int8)-(p<=.45).astype(np.int8)
def parity(f,s,x,h,cfg,banks,weights,ps):
    import torch, mixture
    key=ident(f,s)
    def model(phase,path):
        q=OLD[phase]/path;check(q,cfg[phase][path])
        with np.load(q,allow_pickle=False) as z:return {k:torch.from_numpy(z[k].copy()) for k in z.files}
    def infer(net,state,prefix,data,target,gate=False):
        net.load_state_dict({k[len(prefix):]:v for k,v in state.items() if k.startswith(prefix)},strict=True)
        net.eval()
        with torch.no_grad():
            for i in range(0,len(data),32768):
                z=net(torch.from_numpy(np.ascontiguousarray(data[i:i+32768])))
                q=(torch.softmax(z,1).numpy() if gate else torch.sigmoid(z).numpy().ravel())
                expected=target[i:i+len(q)]
                require(np.max(abs(q-expected))<=1e-12 and (gate or np.array_equal(call(q),call(expected))),'checkpoint mismatch')
    for j,k in enumerate(['E1','E2','E3','E4','S']):
        infer(mixture.expert(f,s,k),model('a',f'models/{key}/{k}/selected.npz'),'',x,ps['S'] if k=='S' else banks['P'][:,j])
    for k in ('A','N'):
        infer(mixture.gate(f,s,k),model('a',f'allocators/{key}/{k}/selected.npz'),'',h,weights[k],True)
        state=model('b',f'fits/{key}/{k}j/selected.npz')
        infer(mixture.gate(f,s,k),state,'router.',h,weights[k+'j'],True)
        for j in range(4):
            infer(mixture.expert(f,s,f'E{j+1}'),state,f'bank.{j}.',x,banks['P_'+k+'j'][:,j])

