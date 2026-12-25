"""Guarded independent reconstruction of inherited 4A account state."""
import hashlib,json,os,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2];P=R.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';SRC=P/'phase4a_runner/src';P3=R.parent/'gate_hierarchical_moe_phase3a_20261221T222741Z'
sys.path[:0]=[str(Path(__file__).resolve().parent),str(SRC)]
import torch
from cross_keys import Key
import input_bridge,kernels4b
from grid4a import Grid
from decimal4a import DecimalMidpoint

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def main():
 if int(os.environ.get('PHASE4A_GUARD_PID','0'))!=os.getppid():raise RuntimeError('actual guard parent required')
 torch.set_num_threads(1);m=json.loads((P/'CODE_MANIFEST.json').read_text());scient=json.loads((P/'SCIENCE_COMPLETE.json').read_text())
 for name in ('grid4a.py','decimal4a.py','inputs4a.py'):
  if sha(SRC/name)!=m['src/'+name]:raise ValueError('parent source changed '+name)
 if sha(P/'CODE_MANIFEST.json')!='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5' or sha(P/'SCIENCE_COMPLETE.json')!='22d7f120d46affa5bc3974d34709fa374d1f5cf8e4cfc15ab6364fa6c23fbda0':raise ValueError('parent manifest or science receipt')
 grid=Grid();dec=DecimalMidpoint()
 for fold in (1,2,3):
  year=2022+fold;lo=input_bridge._ms(year);hi=input_bridge._ms(year+1)
  q=grid.read(lo,hi);ident=grid._identity();prices={f'{year}-{i:02}':grid.months[f'{year}-{i:02}']['sha256'] for i in range(1,13)}
  for seed in (42,43,44):
   for cond in ('X1','X2'):
    for arm in ('A','N'):
     k=Key(fold,seed,seed,cond,arm);pin=scient['files'][f'forecasts/{k.upstream}/COMMIT.json'];cp=scient['files'][f'cells/{k.upstream}/COMMIT.json']
     dest=R/'receipts'/('account_state_'+k.name+'.json')
     if dest.exists():
      prior=json.loads(dest.read_text())
      if prior.get('status')!='pass_diagonal_account_state' or prior.get('key')!=k.name or prior.get('science_sha256')!=sha(P/'SCIENCE_COMPLETE.json') or prior.get('cell_commit_sha256')!=cp or prior.get('forecast_commit_sha256')!=pin:raise ValueError('existing receipt invalid')
      continue
     E=input_bridge.load_evaluation(P,k,forecast_commit_sha256=pin,root3a=P3)
     out=kernels4b.verify_diagonal_account(P,k,E,forecast_commit_sha256=pin,cell_commit_sha256=cp,price_hashes=prices,grid_identity=ident,grid=q,exact_direction=dec.direction)
     doc={'status':'pass_diagonal_account_state','key':k.name,'science_sha256':sha(P/'SCIENCE_COMPLETE.json'),'forecast_commit_sha256':pin,'cell_commit_sha256':cp,'days':len(out['daily']),'trades':len(out['trades']),'scope':'independent accounting, state, first-hit and price-path validation of inherited account'}
     dest=R/'receipts'/('account_state_'+k.name+'.json')
     if dest.exists():
      if json.loads(dest.read_text())!=doc:raise ValueError('existing receipt differs')
     else:
      tmp=dest.with_suffix('.tmp');tmp.write_text(json.dumps(doc,sort_keys=True)+'\n');os.replace(tmp,dest)
     print(json.dumps(doc),flush=True)
     if '--first' in sys.argv:return
if __name__=='__main__':main()
