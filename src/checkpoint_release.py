"""Package and independently verify inference checkpoints; references remain local."""
import argparse,hashlib,json,shutil,sys
from pathlib import Path
import numpy as np,pandas as pd,torch
from study import MoE

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def prediction(path,raw):
 c=torch.load(path,map_location='cpu',weights_only=False);m=torch.nn.Linear(16,1) if '_linear_' in Path(path).name else MoE(16,8,True);m.load_state_dict(c['model']);m.eval();z=np.clip((raw-c['mean'])/c['std'],-20,20).astype('float32')
 with torch.no_grad():return m(torch.tensor(z)).reshape(-1).numpy()
def main():
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['build','verify']);p.add_argument('--source',default='runs/nested');p.add_argument('--release',default='runs/nested-release');p.add_argument('--references',default='runs/nested-release-verification');a=p.parse_args();src=Path(a.source);out=Path(a.release);ref=Path(a.references);out.mkdir(parents=True,exist_ok=True);ref.mkdir(parents=True,exist_ok=True)
 if a.mode=='build':
  # Synthetic inputs derived from each training scaler: no market observations or per-origin forecasts.
  entries=[]
  for f in sorted(src.glob('*_best.pt')):
   c=torch.load(f,map_location='cpu',weights_only=False);raw=np.asarray(c['mean'],dtype='float32')[None,:]+np.random.default_rng(42).normal(size=(32,16)).astype('float32')*np.asarray(c['std'],dtype='float32')[None,:];y=prediction(f,raw);np.savez(ref/(f.stem+'.npz'),features=raw,predictions=y);shutil.copy2(f,out/f.name);entries.append({'file':f.name,'sha256':digest(out/f.name),'fold':c['fold'],'seed':c['seed'],'model':'linear' if '_linear_' in f.name else 'moe','selected_epoch':c['epoch'],'learning_rate':c['lr'],'source_commit':'a060b41','scaler':'included in checkpoint','use':'inference; no optimizer or random state, not exact training resumption'})
  assert len(entries)==24;shutil.copy2(src/'learning_curves.csv',out/'learning_curves.csv');(out/'manifest.json').write_text(json.dumps({'checkpoints':entries,'learning_curves':{'file':'learning_curves.csv','sha256':digest(out/'learning_curves.csv')},'reference_method':'synthetic feature vectors and predictions stored locally; no per-origin records published'},indent=2));print('packaged',len(entries),'inference checkpoints')
 else:
  m=json.loads((out/'manifest.json').read_text());assert len(m['checkpoints'])==24
  for e in m['checkpoints']:
   f=out/e['file'];assert digest(f)==e['sha256'];r=np.load(ref/(f.stem+'.npz'));pred=prediction(f,r['features']);assert np.array_equal(pred,r['predictions']),f.name;print('verified',f.name,flush=True)
  assert digest(out/m['learning_curves']['file'])==m['learning_curves']['sha256'];print('verified all 24 inference checkpoints and learning curves')
if __name__=='__main__':main()
