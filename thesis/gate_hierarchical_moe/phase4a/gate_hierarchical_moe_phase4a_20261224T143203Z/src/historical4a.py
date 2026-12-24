"""Read-only reconstruction of original Phase 3A forecasts; never opens E labels."""
import json,os
import numpy as np
import torch
from inputs4a import ROOT,EX
from feature_stage4a import sha,atomic,STOP
from mixture3a_reference import expert,gate

def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('historical parity requires resource guard')
 a=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z';p2=EX/'gate_hierarchical_moe_phase2_20261221T095433Z';p1=EX/'gate_hierarchical_moe'
 ac=a/'CONFIG_FROZEN.json';pc=p2/'CONFIG_FROZEN.json'
 if sha(ac)!='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8' or sha(pc)!='dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5':raise ValueError('historical config digest')
 ah=json.loads(ac.read_text())['artifact_sha256'];ph=json.loads(pc.read_text())['artifact_sha256'];head=p2/'HEAD_FIT_CONFIG.json'
 if sha(head)!=ph['HEAD_FIT_CONFIG.json']:raise ValueError('transform config mismatch')
 th=json.loads(head.read_text())['dependencies']['transform_hashes'];feat=p2/'data/development_features.npz'
 if sha(feat)!='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff':raise ValueError('feature input mismatch')
 with np.load(feat,allow_pickle=False) as z:f={k:z[k] for k in ('timestamp','log_v','T','Z','J','R','I','D')}
 ft=f['timestamp'];records=[];torch.set_num_threads(1)
 def checked(root,hashes,name):
  path=root/name
  if name not in hashes or sha(path)!=hashes[name]:raise ValueError('historical artifact mismatch '+name)
  return path
 for fold in (1,2,3):
  sp=checked(a,ah,f'models/fold{fold}_scaler.json');sc=json.loads(sp.read_text());mean=np.array(sc['mean']);scale=np.array(sc['scale']);constant=np.array(sc['constant'],dtype=bool)
  for seed in (42,43,44):
   name=f'data/fold{fold}_seed{seed}_E.npz';marker=name.replace('_E.npz','_E_COMMIT.json');source=checked(a,ah,name);mp=checked(a,ah,marker);commit=json.loads(mp.read_text())
   routed=checked(a,ah,f'data/fold{fold}_seed{seed}_routed_COMMIT.json')
   if commit['sha256']!=sha(source) or json.loads(routed.read_text()).get('E_labels_accessed') is not False:raise ValueError('E stream commit mismatch')
   oldp2=checked(p2,ph,f'data/fold{fold}_seed{seed}_streams.npz')
   with np.load(source,allow_pickle=False) as z, np.load(oldp2,allow_pickle=False) as p:
    t=z['timestamp'];b=z['B'];P=z['P'];h=z['h'];wa=z['weight_A'];wn=z['weight_N'];pa=z['p_A'];pn=z['p_N'];pf=z['p_F']
    n=len(t)
    if t.dtype!=np.int64 or n!=[516535,506530,522725][fold-1] or t[-1]>=STOP or np.any(np.diff(t)<=0) or not np.array_equal(t,p['timestamp']) or not np.array_equal(b,p['B']):raise ValueError('historic breakout or clock changed')
    if P.shape!=(n,4) or h.shape!=(n,5) or wa.shape!=(n,4) or wn.shape!=(n,4):raise ValueError('historic prediction shapes')
    if not all(np.isfinite(v).all() for v in (b,P,h,wa,wn,pa,pn,pf)) or not ((b>=0)&(b<=1)&(P>=0).all(axis=1)&(P<=1).all(axis=1)).all():raise ValueError('invalid historical probabilities')
    for w in (wa,wn):
     if np.any(w<0) or not np.allclose(w.sum(axis=1),1,rtol=0,atol=1e-12):raise ValueError('invalid historical weights')
    for got,weight in ((pa,wa),(pn,wn),(pf,np.full((1,4),.25))):
     if not np.allclose(got,np.sum(P*weight,axis=1),rtol=0,atol=1e-12):raise ValueError('historic mixture discrepancy')
    tf=p1/f'runs/phase1/fold{fold}_seed{seed}/transforms.json'
    if sha(tf)!=th[f'fold{fold}_seed{seed}']:raise ValueError('native threshold transform mismatch')
    cutoff=json.loads(tf.read_text())['training_hit_prevalence']
    tf42=p1/f'runs/phase1/fold{fold}_seed42/transforms.json';tr=json.loads(tf42.read_text());mu=np.array(tr['mean']);sd=np.maximum(np.array(tr['std']),1e-8)
    candidates=np.unique(np.r_[np.linspace(0,n-1,128,dtype=int),np.argsort(np.abs(pn-.55))[:16],np.argsort(np.abs(pn-.45))[:16],np.argsort(np.abs(b-cutoff))[:16],np.argsort(np.abs(b-.20))[:16]])
    ix=np.searchsorted(ft,t[candidates]);
    if np.any(ix>=len(ft)) or not np.array_equal(ft[ix],t[candidates]):raise ValueError('historical feature keys not found')
    ctx=(np.column_stack((f['log_v'][ix],np.abs(f['T'][ix]),np.abs(f['Z'][ix])))-mu)/sd
    hh=np.column_stack((ctx,f['I'][ix],f['D'][ix]));xx=np.column_stack((f['T'][ix],f['Z'][ix],f['J'][ix],f['R'][ix],hh));xx=(xx-mean)/scale;xx[:,constant]=0
    if not np.allclose(hh,h[candidates],rtol=0,atol=1e-12):raise ValueError('historic context reconstruction discrepancy')
    predicted=[]
    for slot in ('E1','E2','E3','E4'):
     pth=checked(a,ah,f'models/fold{fold}_seed{seed}/{slot}/selected.npz');model=expert(fold,seed,slot)
     with np.load(pth,allow_pickle=False) as q:state={key:torch.from_numpy(q[key].copy()) for key in q.files}
     model.load_state_dict(state);model.eval()
     with torch.no_grad():predicted.append(torch.sigmoid(model(torch.from_numpy(xx))).numpy().reshape(-1))
    if not np.allclose(np.column_stack(predicted),P[candidates],rtol=0,atol=1e-12):raise ValueError('expert reconstruction discrepancy')
    for kind,oldw in (('A',wa),('N',wn)):
     path=checked(a,ah,f'allocators/fold{fold}_seed{seed}/{kind}/selected.npz');model=gate(fold,seed,kind)
     with np.load(path,allow_pickle=False) as q:state={key:torch.from_numpy(q[key].copy()) for key in q.files}
     model.load_state_dict(state);model.eval()
     with torch.no_grad():calc=torch.softmax(model(torch.from_numpy(hh)),dim=1).numpy()
     if not np.allclose(calc,oldw[candidates],rtol=0,atol=1e-12):raise ValueError('gate reconstruction discrepancy')
    records.append({'fold':fold,'seed':seed,'rows':n,'sampled':len(candidates),'native_cutoff':cutoff,'original_breakout_exact':True})
    print(json.dumps({'phase':'historical_parity','verified_cells':len(records),'fold':fold,'seed':seed}),flush=True)
 atomic('historical_forecast_parity.json',{'status':'pass','E_labels_accessed':False,'records':records});return records
