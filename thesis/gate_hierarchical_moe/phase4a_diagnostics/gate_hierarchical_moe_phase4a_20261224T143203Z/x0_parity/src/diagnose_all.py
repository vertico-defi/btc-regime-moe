"""Reconstruct all nine original cells from authenticated pre-2026 inputs."""
import gc,importlib.util,json,os,sys
from pathlib import Path
import numpy as np
import torch
ROOT=Path(__file__).resolve().parents[2];EX=ROOT.parent;sys.path.insert(0,str(ROOT/'phase4a_runner/src'))
from feature_stage4a import sha
from training4a import expert,gate

def require(ok,msg):
 if not ok:raise ValueError(msg)

def main():
 require(os.environ.get('PHASE4A_GUARD_PID'),'guard required');torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
 utility=(Path.home()/'Downloads/phase4a_x0_parity.py');require(sha(utility)=='ce6714e7d20fb4374682dad64682e5107a92da34b3c5f6146136005f26121616','utility hash');s=importlib.util.spec_from_file_location('external_phase4a_diagnostic',utility);diag=importlib.util.module_from_spec(s);s.loader.exec_module(diag)
 a=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z';cfg=a/'CONFIG_FROZEN.json';require(sha(cfg)=='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8','phase3a config');hashes=json.loads(cfg.read_text())['artifact_sha256']
 def checked(rel):
  p=a/rel;require(sha(p)==hashes[rel],'phase3a artifact '+rel);return p
 source=EX/'gate_hierarchical_moe_phase2_20261221T095433Z/data/development_features.npz'
 with np.load(source,allow_pickle=False) as z:t=z['timestamp'];require(int(t[-1])<diag.STOP_MS,'reserved source')
 require(sha(source)=='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff','feature source')
 with np.load(source,allow_pickle=False) as z:feature={k:z[k] for k in ('timestamp','T','Z','J','R')}
 records=[]
 for fold in (1,2,3):
  scaler=json.loads(checked(f'models/fold{fold}_scaler.json').read_text());mean=np.asarray(scaler['mean']);scale=np.asarray(scaler['scale']);constant=np.asarray(scaler['constant'],dtype=bool)
  for seed in (42,43,44):
   bank=checked(f'data/fold{fold}_seed{seed}_bank.npz');route=checked(f'data/fold{fold}_seed{seed}_routed.npz');epath=checked(f'data/fold{fold}_seed{seed}_E.npz');models={}
   for name in ('E1','E2','E3','E4','A','N'):
    rel=('allocators' if name in ('A','N') else 'models')+f'/fold{fold}_seed{seed}/{name}/selected.npz';path=checked(rel);net=gate(fold,seed,name,'X0') if name in ('A','N') else expert(fold,seed,name,'X0')
    with np.load(path,allow_pickle=False) as z:net.load_state_dict({k:torch.from_numpy(z[k].copy()) for k in z.files},strict=True)
    net.eval();models[name]=net
   with np.load(bank,allow_pickle=False) as b,np.load(route,allow_pickle=False) as r,np.load(epath,allow_pickle=False) as e:
    t=b['timestamp'];require(int(t[-1])<diag.STOP_MS,'reserved bank');ix=diag.positions(feature['timestamp'],t);h=b['h'];X=np.column_stack((feature['T'][ix],feature['Z'][ix],feature['J'][ix],feature['R'][ix],h));X=(X-mean)/scale;X[:,constant]=0
    calls=diag.torch_calls([models[k] for k in ('E1','E2','E3','E4')],{k:models[k] for k in ('A','N')});full=diag.full_clock(t,X,h,*calls);result=diag.check_reconstruction(full,b,r,e)
    failures={k:v for k,v in result.items() if not v['exact']};record={'fold':fold,'seed':seed,'clock_rows':len(t),'E_rows':len(e['timestamp']),'checks':len(result),'failures':failures};records.append(record)
    print(json.dumps({'phase':'original_full_clock_reconstruction',**record}),flush=True)
    require(not failures,'original full-clock reconstruction failed')
   del X,h,ix,full,models;gc.collect()
 result={'status':'pass','scope':'nine original full-clock predictions reconstructed from authenticated inputs; no E outcomes','utility_sha256':sha(utility),'records':records}
 target=ROOT/'diagnostics/x0_parity/all_original_cells.json';tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');os.replace(tmp,target)
if __name__=='__main__':main()
