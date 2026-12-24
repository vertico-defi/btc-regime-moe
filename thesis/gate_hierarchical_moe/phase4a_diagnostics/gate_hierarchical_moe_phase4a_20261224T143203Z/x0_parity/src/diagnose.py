"""Guarded read-only comparison of authenticated pre-2026 Phase 3A/4A artifacts."""
import hashlib,importlib.util,json,os,sys
from pathlib import Path
import numpy as np
import torch
ROOT=Path(__file__).resolve().parents[2];EX=ROOT.parent;SRC=ROOT/'phase4a_runner/src';sys.path.insert(0,str(SRC))
from feature_stage4a import sha
from training4a import fold_inputs,expert,gate
from training_labels4a import training_labels,PURGE

def require(ok,msg):
 if not ok:raise ValueError(msg)

def main():
 require(os.environ.get('PHASE4A_GUARD_PID'),'resource guard required');torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
 utility=(Path.home()/'Downloads/phase4a_x0_parity.py');require(sha(utility)=='ce6714e7d20fb4374682dad64682e5107a92da34b3c5f6146136005f26121616','diagnostic utility hash')
 spec=importlib.util.spec_from_file_location('external_phase4a_diagnostic',utility);diag=importlib.util.module_from_spec(spec);spec.loader.exec_module(diag)
 require(sha(ROOT/'DESIGN_FROZEN.json')=='76f57b20bad1ca89198bf0a65ff0089295923ae208a32a3f705cb0fe183343c3','phase4 design hash')
 a=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z';p2=EX/'gate_hierarchical_moe_phase2_20261221T095433Z';cfg=a/'CONFIG_FROZEN.json';require(sha(cfg)=='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8','phase3a config hash');hashes=json.loads(cfg.read_text())['artifact_sha256']
 def checked(rel):
  p=a/rel;require(sha(p)==hashes[rel],'phase3a artifact '+rel);return p
 bank=checked('data/fold1_seed42_bank.npz');route=checked('data/fold1_seed42_routed.npz');old_e=checked('data/fold1_seed42_E.npz');scaler=checked('models/fold1_scaler.json')
 bc=ROOT/'models/fold1_seed42/streams/B0/BC.npz';bcmeta=json.loads((bc.parent/'COMMIT.json').read_text());require(sha(bc)==bcmeta['sha256'],'phase4 BC hash')
 new_e=ROOT/'forecasts/fold1_seed42/E.npz';newmeta=json.loads((new_e.parent/'COMMIT.json').read_text());require(sha(new_e)==newmeta['E_sha256'],'phase4 E hash')
 f=p2/'data/development_features.npz'
 with np.load(f,allow_pickle=False) as z:clock=z['timestamp'];require(int(clock[-1])<diag.STOP_MS,'reserved features')
 require(sha(f)=='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff','phase2 features hash')
 params={};networks={};newnets={}
 for kind in ('E1','E2','E3','E4','A','N'):
  oldrel=('allocators' if kind in ('A','N') else 'models')+'/fold1_seed42/'+kind+'/selected.npz';oldpath=checked(oldrel);newpath=ROOT/f'models/fold1_seed42/X0/{kind}/selected.npz';mark=json.loads((newpath.parent/'COMMIT.json').read_text());require(sha(newpath)==mark['selected_sha256'],'phase4 selected '+kind)
  old=gate(1,42,kind,'X0') if kind in ('A','N') else expert(1,42,kind,'X0');new=gate(1,42,kind,'X0') if kind in ('A','N') else expert(1,42,kind,'X0')
  with np.load(oldpath,allow_pickle=False) as o,np.load(newpath,allow_pickle=False) as n:
   require(set(o.files)==set(n.files),'model keys');params[kind]={'exact':all(np.array_equal(o[k],n[k]) for k in o.files),'differing_values':sum(int(np.count_nonzero(o[k]!=n[k])) for k in o.files),'max_abs':max(float(np.max(np.abs(o[k]-n[k]))) for k in o.files)};old.load_state_dict({k:torch.from_numpy(o[k].copy()) for k in o.files});new.load_state_dict({k:torch.from_numpy(n[k].copy()) for k in n.files})
  old.eval();new.eval();networks[kind]=old;newnets[kind]=new
 with np.load(bank,allow_pickle=False) as b,np.load(route,allow_pickle=False) as r,np.load(old_e,allow_pickle=False) as e3,np.load(bc,allow_pickle=False) as b4,np.load(new_e,allow_pickle=False) as e4,np.load(f,allow_pickle=False) as features:
  t=b['timestamp'];require(int(t[-1])<diag.STOP_MS,'reserved bank');ix=diag.positions(clock,t);h=b['h'];x=np.column_stack((features['T'][ix],features['Z'][ix],features['J'][ix],features['R'][ix],h));s=json.loads(scaler.read_text());x=(x-np.asarray(s['mean']))/np.asarray(s['scale']);x[:,np.asarray(s['constant'],dtype=bool)]=0
  out,masks,sc,views=fold_inputs(1);checks={};labels={}
  for name in ('A_fit','A_validation','B_fit','B_validation','C'):
   mask=masks[name];keys=out['t'][mask]
   if name.startswith('A_'):
    # The full reference forecast clock begins at B; A is validated through its selected model fingerprints and scalers.
    labels[name]={'rows':int(mask.sum()),'upper':int(out['y'][mask].sum()),'scope':'phase4 bounded training labels'};continue
   pos=diag.positions(t,keys);checks[name+'/X']=diag.difference(keys,x[pos],views['X0'][0][mask]);checks[name+'/h']=diag.difference(keys,h[pos],views['X0'][1][mask]);labels[name]={'rows':len(keys),'upper':int(out['y'][mask].sum()),'scope':'phase4 bounded training labels'}
  saved=diag.audit_saved(b,r,e3,b4,e4);oldcalls=diag.torch_calls([networks[k] for k in ('E1','E2','E3','E4')],{k:networks[k] for k in ('A','N')});full=diag.full_clock(t,x,h,*oldcalls);reconstruction=diag.check_reconstruction(full,b,r,e3)
  subsets={}
  for split in ('B_fit','B_validation','C'):
   keys=b4['t_'+split];allrows=diag.take(full,keys);first=diag.subset_first(t,x,h,keys,*oldcalls);subsets[split+'/expert_logits']=diag.difference(keys,allrows['expert_logits'],first['expert_logits'])
  et=e3['timestamp'];full_e=diag.take(full,et);part=diag.subset_first(t,x,h,et,*oldcalls);chunked=diag.subset_first(t,x,h,et,*oldcalls,chunk_gates=True)
  for arm in ('A','N'):
   subsets['E/'+arm+'/subset_gate']=diag.difference(et,full_e['weight_'+arm],part['weight_'+arm]);subsets['E/'+arm+'/chunked_gate']=diag.difference(et,full_e['weight_'+arm],chunked['weight_'+arm])
  newcalls=diag.torch_calls([newnets[k] for k in ('E1','E2','E3','E4')],{k:newnets[k] for k in ('A','N')});newfull=diag.full_clock(t,x,h,*newcalls);sameclock={}
  for arm in ('A','N'):
   sameclock[arm+'/weights']=diag.difference(t,full['weight_'+arm],newfull['weight_'+arm]);sameclock[arm+'/probabilities']=diag.difference(t,full['p_'+arm],newfull['p_'+arm],direction=True)
 result={'status':'diagnostic_only','utility_sha256':sha(utility),'scope':'authenticated fold 1 seed 42, no E outcomes and no 2026 observations','parameters':params,'training_inputs':checks,'label_counts':labels,'saved':saved,'reference_reconstruction':reconstruction,'batch_counterfactuals':subsets,'same_clock_refit':sameclock}
 target=ROOT/'diagnostics/x0_parity/report.json';tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n');os.replace(tmp,target)
 print(json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':main()
