"""Disposable B-data checkpoint recovery fixture; does not alter production fits."""
import hashlib,json,tempfile
from pathlib import Path
import numpy as np,torch
from clock import make_parts,supervised_mask
from gates import fit_gate
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 meta=json.loads((P/'review/forecast_preparation.json').read_text());fp=P/'data/fold1_forecasts.npz';lp=P/'data/training_labels.npz';lm=json.loads((P/'review/training_labels_preparation.json').read_text());assert sha(fp)==meta['records'][0]['forecast_sha256'] and sha(lp)==lm['sha256'];parts=make_parts(json.loads((A/'split_manifest.json').read_text())['folds'][0])
 with np.load(fp,allow_pickle=False) as z:t=z['timestamp'];h=z['h'];pt=z['pT'];pm=z['pM']
 with np.load(lp,allow_pickle=False) as z:ts=z['timestamp'];obs=z['label_observed'];y=z['outcome']
 blocks=[]
 for name,n in (('B_fit',256),('B_validation',64)):
  rows=np.flatnonzero(supervised_mask(ts,*parts[name]));local=y[rows];rows=rows[obs[rows]&np.isin(local,[1,2])][:n];assert len(rows)==n;idx=np.searchsorted(t,ts[rows]);assert np.array_equal(t[idx],ts[rows]);blocks.append((h[idx],pt[idx],pm[idx],(y[rows]==1).astype(float)))
 train,val=blocks;ref,a=fit_gate(train,val,'affine',42,max_epochs=5,patience=20,batch_size=64)
 with tempfile.TemporaryDirectory(prefix='phase2-gate-fixture-',dir=P/'pilot') as temp:
  checkpoint=Path(temp)/'fixture.pt'
  try:fit_gate(train,val,'affine',42,max_epochs=5,patience=20,batch_size=64,checkpoint=checkpoint,fingerprint='isolated-B-fixture',interrupt_after=2)
  except InterruptedError:pass
  else:raise AssertionError('interruption not exercised')
  actual,b=fit_gate(train,val,'affine',42,max_epochs=5,patience=20,batch_size=64,checkpoint=checkpoint,fingerprint='isolated-B-fixture')
  assert a==b
  for x,y in zip(ref.parameters(),actual.parameters()):assert torch.equal(x,y)
  with torch.no_grad():assert torch.equal(ref(torch.from_numpy(val[0])),actual(torch.from_numpy(val[0])))
 result={'status':'pass','fixture':'isolated subset of fold1 B-fit and B-validation','fit_hits':256,'validation_hits':64,'epochs':5,'interrupted_after_epoch':2,'histories_weights_and_predictions_identical':True,'production_fits_modified':False,'E_outcomes_accessed':False};(P/'review/real_gate_recovery.json').write_text(json.dumps(result,indent=2)+'\n');print('REAL_GATE_RECOVERY_PASS',flush=True)
if __name__=='__main__':main()
