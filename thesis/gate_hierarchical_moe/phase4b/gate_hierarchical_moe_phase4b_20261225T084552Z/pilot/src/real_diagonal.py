"""Guarded read-only diagonal model parity, not a production or completion receipt."""
import hashlib,json,os,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2];P=R.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';SRC=P/'phase4a_runner/src';P3=R.parent/'gate_hierarchical_moe_phase3a_20261221T222741Z'
sys.path[:0]=[str(Path(__file__).resolve().parent),str(SRC)]
import numpy as np,torch
from cross_keys import Key
import input_bridge,kernels4b
from training_labels4a import training_labels
from phase1_models_ref4a import calibrate

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 if int(os.environ.get('PHASE4A_GUARD_PID','0'))!=os.getppid():raise RuntimeError('actual guard parent required')
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
 m=json.loads((P/'CODE_MANIFEST.json').read_text());scient=json.loads((P/'SCIENCE_COMPLETE.json').read_text())
 for name in ('training_labels4a.py','phase1_models_ref4a.py','inputs4a.py'):
  if sha(SRC/name)!=m['src/'+name]:raise ValueError('parent source changed '+name)
 if sha(P/'CODE_MANIFEST.json')!='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5':raise ValueError('parent code manifest')
 if sha(P/'SCIENCE_COMPLETE.json')!='22d7f120d46affa5bc3974d34709fa374d1f5cf8e4cfc15ab6364fa6c23fbda0':raise ValueError('science receipt')
 if sha(R.parent/'gate_hierarchical_moe/split_manifest.json')!='cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f':raise ValueError('split')
 keys=[Key(f,s,s,c,a) for f in (1,2,3) for s in (42,43,44) for c in ('X1','X2') for a in ('A','N')]
 if '--first' in sys.argv:keys=keys[:1]
 for k in keys:
  path=R/'receipts'/('model_parity_'+k.name+'.json')
  if path.exists():
   x=json.loads(path.read_text());assert x['status']=='pass_diagonal_model_parity' and x['key']==k.name and x['science_sha256']==sha(P/'SCIENCE_COMPLETE.json');continue
  rel=f'forecasts/{k.upstream}/COMMIT.json';pin=scient['files'][rel]
  tr=input_bridge.load_training(P,k,forecast_commit_sha256=pin,labels_reader=training_labels)
  E=input_bridge.load_evaluation(P,k,forecast_commit_sha256=pin,root3a=P3)
  pred,cal=kernels4b.verify_diagonal_model(P,k,pin,tr,E,calibrate)
  doc={'status':'pass_diagonal_model_parity','key':k.name,'science_sha256':sha(P/'SCIENCE_COMPLETE.json'),'forecast_commit_sha256':pin,'E_rows':len(E.t),'B_fit':len(tr['B_fit'].t),'B_validation':len(tr['B_validation'].t),'C':len(tr['C'].t),'calibration':cal['calibration'],'scope':'B1 expert logits and probabilities, diagonal gate weights, probabilities and C calibration; separate account-state and lineage audits still required'}
  tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(doc,sort_keys=True)+'\n');os.replace(tmp,path)
  print(json.dumps(doc),flush=True)
if __name__=='__main__':main()
