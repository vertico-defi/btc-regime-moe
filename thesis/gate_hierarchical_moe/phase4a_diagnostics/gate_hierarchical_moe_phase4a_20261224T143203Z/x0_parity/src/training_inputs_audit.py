"""Compare original 3A training joins with bounded pre-E Phase 4A inputs."""
import importlib.util,json,os,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];EX=ROOT.parent;sys.path.insert(0,str(ROOT/'phase4a_runner/src'))
from feature_stage4a import sha
from training4a import design,fold_inputs,ms
from training_labels4a import training_labels

def require(ok,msg):
 if not ok:raise ValueError(msg)

def main():
 require(os.environ.get('PHASE4A_GUARD_PID'),'guard required');frozen,dh=design();require(dh=='76f57b20bad1ca89198bf0a65ff0089295923ae208a32a3f705cb0fe183343c3','design')
 a=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z';p2=EX/'gate_hierarchical_moe_phase2_20261221T095433Z';p1=EX/'gate_hierarchical_moe';cfg=a/'CONFIG_FROZEN.json';require(sha(cfg)=='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8','reference config');hashes=json.loads(cfg.read_text())['artifact_sha256']
 source=p2/'data/development_features.npz'
 with np.load(source,allow_pickle=False) as z:t=z['timestamp'];require(int(t[-1])<1767225600000,'reserved feature timestamp')
 require(sha(source)=='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff','feature identity')
 with np.load(source,allow_pickle=False) as z:features={k:z[k] for k in ('timestamp','log_v','T','Z','J','R','I','D')}
 p2cfg=p2/'CONFIG_FROZEN.json';require(sha(p2cfg)=='dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5','phase2 config');head=p2/'HEAD_FIT_CONFIG.json';require(sha(head)==json.loads(p2cfg.read_text())['artifact_sha256']['HEAD_FIT_CONFIG.json'],'head config');transform=p1/'runs/phase1/fold1_seed42/transforms.json';require(sha(transform)==json.loads(head.read_text())['dependencies']['transform_hashes']['fold1_seed42'],'transform hash');tf=json.loads(transform.read_text())
 training_file=a/'code/training_data.py';old_design=json.loads((a/'DESIGN_FROZEN.json').read_text());require(sha(training_file)==old_design['code_sha256']['training_data.py'],'original training source hash');sys.path.insert(0,str(a/'code'));spec=importlib.util.spec_from_file_location('reference_training_data',training_file);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 split=p1/'split_manifest.json';require(sha(split)=='cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f','split hash');cell=json.loads(split.read_text())['folds'][0];bounds={name:tuple(map(ms,cell[name])) for name in ('A','B','C','E')};estart=bounds['E'][0]
 raw=training_labels(features['timestamp'],bounds['A'][0],estart,estart);labels={'timestamp':raw['timestamp'],'label_observed':raw['observed'],'outcome':raw['outcome']};out,masks,sc,views=fold_inputs(1);scaler=a/'models/fold1_scaler.json';require(sha(scaler)==hashes['models/fold1_scaler.json'],'reference scaler');s=json.loads(scaler.read_text());sc3={'mean':np.array(s['mean']),'scale':np.array(s['scale']),'constant':np.array(s['constant'],dtype=bool)}
 parts=[]
 for name in ('A','B'):
  lo,hi=bounds[name];cut=lo+(hi-lo)*85//100;parts.extend(((name+'_fit',lo,cut),(name+'_validation',cut,hi)))
 parts.append(('C',*bounds['C']));records=[]
 for name,lo,hi in parts:
  rows=mod.training_rows(features,labels,lo,hi,tf['mean'],tf['std']);mask=masks[name];expected=mod.apply_scaler(rows['X'],sc3);actual=views['X0'][0][mask];tt=out['t'][mask];labels4=out['y'][mask];checks={'timestamps':np.array_equal(rows['timestamp'],tt),'labels':np.array_equal(rows['target'],labels4),'h':np.array_equal(rows['h'],views['X0'][1][mask]),'X_scaled':np.array_equal(expected,actual)};require(all(checks.values()),'training input mismatch '+name+' '+str(checks));records.append({'partition':name,'rows':len(tt),'checks':checks,'upper':int(labels4.sum())});print(json.dumps({'phase':'training_input_parity',**records[-1]}),flush=True)
 target=ROOT/'diagnostics/x0_parity/training_inputs.json';tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps({'status':'pass','scope':'original training_data.py with physically bounded pre-E labels','design_sha256':dh,'records':records},sort_keys=True,indent=2)+'\n');os.replace(tmp,target)
if __name__=='__main__':main()
