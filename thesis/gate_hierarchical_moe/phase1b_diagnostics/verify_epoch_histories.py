"""Compare checkpoint validation histories against deduplicated epoch log."""
from pathlib import Path
import gzip,csv,torch,json
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe_phase1b_20261219';events={}
with gzip.open(P/'results/epoch_history.csv.gz','rt',newline='') as f:
 for r in csv.DictReader(f):events[(int(r['fold']),int(r['seed']),int(r['budget']),r['arm'],int(r['epoch']))]=r
missing=[];diff=[];n=0
for fold in (1,2,3):
 for seed in (42,43,44):
  for budget in (50,300):
   for arm in ('affine_real','affine_neutral','nonlinear_real','nonlinear_neutral'):
    p=B/f'runs/fold{fold}_seed{seed}/budget{budget}/{arm}.pt';d=torch.load(p,map_location='cpu',weights_only=False)
    for i,val in enumerate(d['state']['history'],1):
     k=(fold,seed,budget,arm,i);n+=1
     if k not in events:missing.append(k)
     elif abs(float(events[k]['validation_loss'])-val)>1e-10:diff.append((k,val,events[k]['validation_loss']))
x={'checkpoint_epochs':n,'matched':n-len(missing)-len(diff),'missing_log_epochs':missing,'mismatches':diff,'note':'training losses are online changing-weight minibatch means; fixed-checkpoint training evaluation and gradients were not recorded.'};(P/'results/epoch_reconciliation.json').write_text(json.dumps(x,indent=2));print('EPOCH_CHECK',n,'missing',len(missing),'mismatch',len(diff),flush=True)
