"""Verify registered checkpoint and embedded scaler hashes without touching outcomes."""
import hashlib,json
from pathlib import Path
import numpy as np,torch

def main():
 manifest=json.loads(Path('reports/fallback-confirmation-freeze.json').read_text());rows=manifest['models'];assert len(rows)==9 and {(x['model'],x['seed']) for x in rows}=={(m,s) for m in ['candidate','incumbent','single'] for s in [11,23,37]};out=[]
 for r in rows:
  path=Path(r['checkpoint']);actual=hashlib.sha256(path.read_bytes()).hexdigest();c=torch.load(path,map_location='cpu',weights_only=False);h=hashlib.sha256()
  for field in ['mean','std']:
   h.update(field.encode()+b'\0');h.update(np.ascontiguousarray(np.asarray(c[field],dtype='<f8')).tobytes())
  scaler=h.hexdigest();assert actual==r['checkpoint_sha256'] and scaler==r['scaler_sha256_float64_le'] and c['lr']==r['learning_rate'] and c['best_epoch']==r['selected_epoch'];out.append({'model':r['model'],'seed':r['seed'],'checkpoint_sha256':actual,'scaler_sha256':scaler,'status':'verified'})
 Path('runs/fallback_confirmation').mkdir(parents=True,exist_ok=True);Path('runs/fallback_confirmation/checkpoint-verification.json').write_text(json.dumps(out,indent=2)+'\n');print('phase=checkpoint_hashes_verified count=9',flush=True)
if __name__=='__main__':main()
