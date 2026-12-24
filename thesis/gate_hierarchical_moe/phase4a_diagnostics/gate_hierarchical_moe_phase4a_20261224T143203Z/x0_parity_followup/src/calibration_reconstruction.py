"""Rebuild C calibration from independently reconstructed full-clock predictions."""
import importlib.util,json,os,sys
from pathlib import Path
import numpy as np
import torch
ROOT=Path(__file__).resolve().parents[2];EX=ROOT.parent;sys.path.insert(0,str(ROOT/'phase4a_runner/src'))
from feature_stage4a import sha
from training4a import expert,gate,fold_inputs
from phase1_models_ref4a import calibrate

def require(ok,msg):
 if not ok:raise ValueError(msg)

def main():
 require(os.environ.get('PHASE4A_GUARD_PID'),'guard required');torch.set_num_threads(1);torch.use_deterministic_algorithms(True);utility=(Path.home()/'Downloads/phase4a_x0_parity.py');require(sha(utility)=='ce6714e7d20fb4374682dad64682e5107a92da34b3c5f6146136005f26121616','utility hash');s=importlib.util.spec_from_file_location('external_phase4a_diagnostic',utility);diag=importlib.util.module_from_spec(s);s.loader.exec_module(diag)
 a=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z';cfg=a/'CONFIG_FROZEN.json';require(sha(cfg)=='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8','reference config');hashes=json.loads(cfg.read_text())['artifact_sha256']
 def checked(rel):
  p=a/rel;require(sha(p)==hashes[rel],'reference hash '+rel);return p
 source=EX/'gate_hierarchical_moe_phase2_20261221T095433Z/data/development_features.npz'
 with np.load(source,allow_pickle=False) as z:t=z['timestamp'];require(int(t[-1])<diag.STOP_MS,'reserved features')
 require(sha(source)=='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff','feature source');models={}
 for name in ('E1','E2','E3','E4','A','N'):
  path=checked(('allocators' if name in ('A','N') else 'models')+f'/fold1_seed42/{name}/selected.npz');net=gate(1,42,name,'X0') if name in ('A','N') else expert(1,42,name,'X0')
  with np.load(path,allow_pickle=False) as z:net.load_state_dict({k:torch.from_numpy(z[k].copy()) for k in z.files},strict=True)
  net.eval();models[name]=net
 with np.load(checked('data/fold1_seed42_bank.npz'),allow_pickle=False) as b,np.load(checked('data/fold1_seed42_routed.npz'),allow_pickle=False) as route,np.load(checked('data/fold1_seed42_E.npz'),allow_pickle=False) as e,np.load(source,allow_pickle=False) as f:
  t=b['timestamp'];ix=diag.positions(f['timestamp'],t);h=b['h'];X=np.column_stack((f['T'][ix],f['Z'][ix],f['J'][ix],f['R'][ix],h));s=json.loads(checked('models/fold1_scaler.json').read_text());X=(X-np.array(s['mean']))/np.array(s['scale']);X[:,np.array(s['constant'],dtype=bool)]=0
  calls=diag.torch_calls([models[k] for k in ('E1','E2','E3','E4')],{k:models[k] for k in ('A','N')});full=diag.full_clock(t,X,h,*calls);check=diag.check_reconstruction(full,b,route,e);require(all(x['exact'] for x in check.values()),'full-clock mismatch')
  inputs,masks,_,_=fold_inputs(1);mask=masks['C'];keys=inputs['t'][mask];labels=inputs['y'][mask];selected=diag.take(full,keys);records={}
  for arm in ('F','A','N'):
   computed=calibrate(selected['p_'+arm],labels,intercept=False,penalty=1e-4);stored=json.loads(checked(f'calibration/fold1_seed42_{arm}.json').read_text())['calibration'];require(computed==stored,'C calibration mismatch '+arm);records[arm]=computed
  payload={'status':'pass_diagnostic_only','scope':'full-clock generated predictions, bounded pre-E C labels, no E outcomes','C_hits':len(keys),'calibrations':records};target=ROOT/'diagnostics/x0_parity/reconstructed_calibration.json';tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(payload,sort_keys=True,indent=2)+'\n');os.replace(tmp,target);print(json.dumps(payload),flush=True)
if __name__=='__main__':main()
