"""Conservative pilot-measured production storage gate."""
import json,shutil
from pathlib import Path
import scope5c
import freeze5c,parent_audit5c as auth,store5c
GIB=1024**3
def run(root,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 design=freeze5c.verify(root);pilot=root/'pilot/INTEGRATED_VERIFIED.json';p=json.loads(pilot.read_text());days=p['days']
 if p.get('status')!='pass_integrated_real_pilot' or p.get('design_sha256')!=design or not 7<=days<365:raise ValueError('verified pilot required')
 sizes=[(root/'pilot/accounts'/f'fold3_e42_{name}_p20'/'arrays.npz').stat().st_size for name in ('E1','K6N','K6')];annual=[]
 for seed in (42,43,44):
  for policy in ('E1','K6'):annual.append((scope5c.parent(root)/'accounts'/f'fold3_e{seed}_{policy}_p20'/'arrays.npz').stat().st_size)
 per_account=max(max(annual)*4,max(sizes)*365//days*4);remaining=3*per_account+2*GIB;budget=json.loads((root/'space_budget.json').read_text());reserve=int(budget['reserve_bytes']);free=shutil.disk_usage(root).free;required=reserve+6*GIB+remaining
 if reserve<15032385536 or free<required:raise ValueError(f'insufficient disk headroom: available={free} required={required} shortfall={max(0,required-free)}')
 result={'status':'pass_pilot_measured_storage_budget','design_sha256':design,'pilot_sha256':auth.sha(pilot),'pilot_days':days,'pilot_account_bytes':sizes,'parent_annual_max_bytes':max(annual),'conservative_per_new_account_bytes':per_account,'estimated_remaining_peak_bytes':remaining,'protected_reserve_bytes':reserve,'inherited_guard_overhead_bytes':6*GIB,'available_bytes':free,'required_bytes':required,'shortfall_bytes':0};store5c.put_once(root/'pilot/STORAGE_BUDGET.json',store5c.encode(result));return result
