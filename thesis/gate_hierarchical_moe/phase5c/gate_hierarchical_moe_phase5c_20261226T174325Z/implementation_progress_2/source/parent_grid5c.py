"""Independently validate inherited account traces against one bounded year."""
import json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import numpy as np
import bridge5c,parent_audit5c as auth,parent_accounts5c,replay5c
from registry5c import Key
def main():
 if not auth.guarded():raise RuntimeError('physical resource guard required')
 if len(sys.argv)!=2 or sys.argv[1] not in ('1','2','3'):raise ValueError('one registered fold required')
 fold=int(sys.argv[1]);receipt=json.loads((ROOT/'receipts/PARENT_ACCOUNTS.json').read_text())
 if receipt.get('status')!='pass_parent_forecast_and_account_commitments' or receipt.get('accounts')!=18:raise ValueError('parent account commitments missing')
 parent=bridge5c.open_parent(ROOT,auth.guarded);grid,identity,hashes,exact,_=parent.market(fold)
 if set(hashes)!={f'{2022+fold}-{m:02}' for m in range(1,13)}:raise ValueError('annual grid source inventory')
 rows=[]
 for seed in (42,43,44):
  if not auth.guarded():raise RuntimeError('lost physical resource guard')
  key=f'fold{fold}_e{seed}';folder=auth.PARENT/'forecasts'/key;_,_,path=parent_accounts5c.unit(folder,'evaluation_forecast',key)
  with np.load(path,allow_pickle=False) as z:t=z['timestamp'];b=z['breakout'];pol=z['policies']
  for policy,index in (('E1',0),('K6',10)):
   k=Key(fold,seed,policy);af=auth.PARENT/'accounts'/k.name;_,_,ap=parent_accounts5c.unit(af,'annual_account',k.name)
   with np.load(ap,allow_pickle=False) as z:out={name:z[name] for name in z.files}
   replay5c.validate(k,t,b,pol[:,index],grid,exact,out)
   rows.append({'key':k.name,'account_sha256':auth.sha(ap),'forecast_commit_sha256':auth.sha(folder/'COMMIT.json')})
   print(json.dumps({'fold':fold,'seed':seed,'policy':policy,'state':'bounded_grid_validated'}),flush=True)
 if len(rows)!=6:raise ValueError('account inventory')
 result={'status':'pass_parent_grid_validation','fold':fold,'accounts':rows,'grid_month_hashes':hashes,'grid_identity':list(identity),'limits':'Validation only; no parent replays or new policy account executed.'}
 p=ROOT/'receipts'/f'PARENT_GRID_F{fold}.json';fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':result['status'],'fold':fold,'accounts':len(rows)}),flush=True)
if __name__=='__main__':main()
