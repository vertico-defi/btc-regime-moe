"""Read-only substantive fingerprint audit of the 20 completed Phase 4A fits."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
import torch
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'phase4a_runner/src'))
from feature_stage4a import sha
from training4a import design,fold_inputs,data_hash

def require(ok,msg):
 if not ok:raise ValueError(msg)

def main():
 require(os.environ.get('PHASE4A_GUARD_PID'),'guard required');torch.set_num_threads(1);frozen,dh=design();require(dh=='76f57b20bad1ca89198bf0a65ff0089295923ae208a32a3f705cb0fe183343c3','original design')
 out,masks,sc,views=fold_inputs(1);y=out['y'];scaler=ROOT/'models/fold1_scalers.json';stored=json.loads(scaler.read_text());require(stored['design']==dh and stored['A_fit_hits']==int(masks['A_fit'].sum()),'scaler identity')
 for name,values in sc.items():
  for field,value in values.items():require(np.array_equal(value,np.asarray(stored['scalers'][name][field],dtype=value.dtype)),'scaler value')
 sh=sha(scaler);streams={}
 for bank in ('B0','B1','B3'):
  path=ROOT/f'models/fold1_seed42/streams/{bank}/BC.npz';m=json.loads((path.parent/'COMMIT.json').read_text());require(sha(path)==m['sha256'] and m['spec']['design_sha256']==dh and m['spec']['scaler_sha256']==sh,'stream integrity')
  with np.load(path,allow_pickle=False) as z:streams[bank]={k:z[k] for k in z.files}
  for key in ('B_fit','B_validation','C'):require(np.array_equal(streams[bank]['t_'+key],out['t'][masks[key]]),'stream timestamp')
 entries=[]
 for condition,kindset,bank in (('X0',('E1','E2','E3','E4','A','N'),'B0'),('X1',('E1','E2','E3','E4','A','N'),'B1'),('X2',('A','N'),'B1'),('X3',('E1','E2','E3','E4','A','N'),'B3')):
  X,H=views[condition]
  for kind in kindset:
   isgate=kind in ('A','N');tr=masks['B_fit' if isgate else 'A_fit'];va=masks['B_validation' if isgate else 'A_validation'];train=(H[tr],y[tr],streams[bank]['z_B_fit']) if isgate else (X[tr],y[tr]);valid=(H[va],y[va],streams[bank]['z_B_validation']) if isgate else (X[va],y[va]);ident={'design':dh,'scaler':sh,'fold':1,'seed':42,'condition':condition,'model':kind,'training_sha256':data_hash((*train,out['t'][tr])),'validation_sha256':data_hash((*valid,out['t'][va]))};fingerprint=hashlib.sha256(json.dumps(ident,sort_keys=True).encode()).hexdigest()
   path=ROOT/f'models/fold1_seed42/{condition}/{kind}';marker=path/'COMMIT.json';m=json.loads(marker.read_text());selected=path/'selected.npz';require(m['status']=='selected' and m['ident']==ident and m['fingerprint']==fingerprint and sha(selected)==m['selected_sha256'],'fit identity '+condition+' '+kind)
   head=path/'checkpoints/HEAD.json';ptr=json.loads(head.read_text());cp=head.parent/ptr['file'];require(cp.parent==head.parent and sha(cp)==ptr['sha256'] and ptr['fingerprint']==fingerprint,'checkpoint identity');state=torch.load(cp,map_location='cpu',weights_only=False)
   require(state['spec']['fingerprint']==fingerprint and state['best_epoch']==m['best_epoch'] and state['epoch']==m['final_epoch'] and state['history']==m['history'],'checkpoint training history');require(state['spec']['max_epochs']==300 and state['spec']['patience']==20 and state['spec']['min_improvement']==1e-7 and state['spec']['batch_size']==512 and state['spec']['lr']==.001,'registered training schedule')
   with np.load(selected,allow_pickle=False) as z:
    require(set(z.files)==set(state['best_state']) and all(np.array_equal(z[k],state['best_state'][k].detach().numpy()) for k in z.files),'selected model vs checkpoint')
   eligible=not (condition=='X0' and isgate);entries.append({'condition':condition,'model':kind,'selected_sha256':sha(selected),'commit_sha256':sha(marker),'checkpoint_sha256':sha(cp),'training_sha256':ident['training_sha256'],'validation_sha256':ident['validation_sha256'],'selected_epoch':m['best_epoch'],'final_epoch':m['final_epoch'],'substantively_eligible_for_adoption':eligible,'reason':'X0 gate trained on subset-first logits' if not eligible else 'unchanged inputs, scaler, source and fit schedule verified'})
 require(len(entries)==20 and sum(x['substantively_eligible_for_adoption'] for x in entries)==18,'fit registry');target=ROOT/'diagnostics/x0_parity/fit_adoption_audit.json';tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps({'status':'pass_audit_only','design_sha256':dh,'scaler_sha256':sh,'entries':entries,'eligible':18,'superseded_candidates':2,'scope':'no adoption performed'},sort_keys=True,indent=2)+'\n');os.replace(tmp,target);print(json.dumps({'status':'pass_audit_only','verified':len(entries),'eligible':18,'superseded_candidates':2}),flush=True)
if __name__=='__main__':main()
