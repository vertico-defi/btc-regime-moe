"""Conservative pilot-measured resource budget; never lowers inherited reserves."""
import json,shutil
from pathlib import Path
import scope6a
import design6a,store6a
ROOT=Path(__file__).resolve().parents[2];B=scope6a.parent5b(ROOT);GIB=1024**3

def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design=design6a.verify(ROOT);pilot=ROOT/'pilot/INTEGRATED_VERIFIED.json';p=json.loads(pilot.read_text());days=p['days']
 if p.get('status')!=scope6a.status('pass_real_pilot_all_five_policies') or p.get('design_sha256')!=design or not 7<=days<365:raise ValueError('verified pilot required')
 sizes=[(ROOT/'pilot/accounts'/f'fold1_e42_{name}_p20'/'arrays.npz').stat().st_size for name in ('G','GC','H','S','P')];annual=[(B/'accounts'/f'fold{f}_e{seed}_F6_p20'/'arrays.npz').stat().st_size for f in (1,2,3) for seed in (42,43,44)];forecast=(ROOT/'pilot/forecasts/fold1/arrays.npz').stat().st_size
 # Include generous multipliers for policy differences and temporary copies.
 per_account=max(max(annual)*4,max(sizes)*365//days*4);remaining=2*GIB+45*per_account+6*forecast;raw=json.loads((ROOT/'space_budget.json').read_text());reserve=int(raw['reserve_bytes']);floor=max(20*GIB,reserve+6*GIB);free=shutil.disk_usage(ROOT).free;required=floor+remaining
 if reserve<15032385536 or free<required:raise ValueError(f'insufficient disk headroom: available={free} required={required} shortfall={max(0,required-free)}')
 out={'status':scope6a.status('pass_measured_storage_budget'),'design_sha256':design,'pilot_days':days,'pilot_account_bytes':sizes,'parent_annual_max_bytes':max(annual),'pilot_forecast_bytes':forecast,'conservative_per_new_account_bytes':per_account,'estimated_remaining_peak_bytes':remaining,'remaining_growth_bytes':remaining,'protected_floor_bytes':floor,'inherited_reserve_bytes':reserve,'inherited_overhead_bytes':6*GIB,'available_bytes':free,'required_bytes':required,'shortfall_bytes':0};store6a.put_once(ROOT/'pilot/STORAGE_BUDGET.json',store6a.encode(out));return out
