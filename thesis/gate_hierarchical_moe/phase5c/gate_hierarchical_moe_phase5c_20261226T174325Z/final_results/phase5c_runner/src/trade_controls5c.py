"""Verify registered 2025 inherited call and fill positive controls."""
import json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import numpy as np
import parent_audit5c as auth,parent_accounts5c
def main():
 if not auth.guarded():raise RuntimeError('physical resource guard required')
 grid=json.loads((ROOT/'receipts/PARENT_GRID_F3.json').read_text())
 if grid.get('status')!='pass_parent_grid_validation':raise ValueError('inherited grid verification missing')
 total={'E1_fills':0,'K6_fills':0,'E1_calls_kept':0,'E1_calls_suppressed':0,'K6_only_raw_calls':0,'opposite_calls':0,'K6_only_fills':0,'K6_only_fills_E1_occupied':0}
 for seed in (42,43,44):
  if not auth.guarded():raise RuntimeError('lost resource guard')
  data={}
  for policy in ('E1','K6'):
   key=f'fold3_e{seed}_{policy}_p20';_,_,p=parent_accounts5c.unit(auth.PARENT/'accounts'/key,'annual_account',key)
   with np.load(p,allow_pickle=False) as z:data[policy]={k:z[k] for k in ('calls','position','trades')}
  a=data['E1'];b=data['K6'];x=a['calls'];y=b['calls'];ta=a['trades'];tb=b['trades'];_,ia,ib=np.intersect1d(ta['entry'],tb['entry'],assume_unique=True,return_indices=True);only=np.ones(len(tb),bool);only[ib]=False;ind=tb['index'][only]
  total['E1_fills']+=len(ta);total['K6_fills']+=len(tb);total['E1_calls_kept']+=int(np.count_nonzero((x!=0)&(x==y)));total['E1_calls_suppressed']+=int(np.count_nonzero((x!=0)&(y==0)));total['K6_only_raw_calls']+=int(np.count_nonzero((x==0)&(y!=0)));total['opposite_calls']+=int(np.count_nonzero((x!=0)&(y!=0)&(x!=y)));total['K6_only_fills']+=int(only.sum());total['K6_only_fills_E1_occupied']+=int(np.count_nonzero(a['position'][ind]!=0))
 expected={'E1_fills':7110,'K6_fills':6170,'E1_calls_kept':18634,'E1_calls_suppressed':3557,'K6_only_raw_calls':0,'opposite_calls':0,'K6_only_fills':1023,'K6_only_fills_E1_occupied':1023}
 if total!=expected:raise ValueError('inherited trade positive controls mismatch: '+json.dumps(total,sort_keys=True))
 result={'status':'pass_inherited_2025_trade_positive_controls','counts':total,'scope':'existing E1 and K6 only; no K6N account or replay'};p=ROOT/'receipts/TRADE_POSITIVE_CONTROLS.json';fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':main()
