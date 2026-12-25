"""Offline inventory and source-summary checks for state-weight diagnostics."""
import hashlib,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def main():
 path=ROOT/'weight_addendum/state_weights.json';v=json.loads((ROOT/'weight_addendum/VERIFIED.json').read_text());x=json.loads(path.read_text());prov=json.loads((ROOT/'review/PROVENANCE.json').read_text());bp=ROOT/'review/tables/expert_banks.json'
 if v.get('status')!='pass_state_weight_addendum' or v.get('output_sha256')!=hashlib.sha256(path.read_bytes()).hexdigest() or x['design_sha256']!=prov['design_sha256'] or x['annual_lock_sha256']!=prov['annual_lock_sha256'] or x['source_banks_sha256']!=hashlib.sha256(bp.read_bytes()).hexdigest():raise ValueError('state-weight provenance mismatch')
 banks=json.loads(bp.read_text());states={(b['fold'],b['upstream_seed'],r['screen'],r['state']):r for b in banks for r in b['states']};rows=x['rows']
 if len(states)!=162 or len(rows)!=1944:raise ValueError('state-weight inventory')
 keys=set()
 for r in rows:
  key=(r['fold'],r['upstream_seed'],r['gate_seed'],r['condition'],r['arm'],r['screen'],r['state'])
  if key in keys or key[0] not in (1,2,3) or key[1] not in (42,43,44) or key[2] not in (42,43,44) or key[3] not in ('X1','X1H') or key[4] not in ('A','N') or key[5] not in ('all','own_p20','all_upstream_p20') or key[6] not in range(6):raise ValueError('invalid state-weight key')
  keys.add(key);source=states[(key[0],key[1],key[5],key[6])]
  if r['B_validation_supported']!=source['B_validation_supported'] or r['E_supported']!=source['supported'] or r['preselected_expert']!=source['preselected_expert'] or r['winner_stable']!=source['winner_stable'] or r['E_preselected_minus_equal_log_loss']!=source['preselected_minus_equal'] or abs(r['posterior_mass']-source['mass'])>1e-8*max(1.,source['mass']):raise ValueError('state-weight source summary mismatch')
  w=r['preselected_mean_gate_weight'];d=r['weight_minus_equal']
  if w is None:
   if d is not None or r['preselected_expert'] is not None:raise ValueError('unsupported selection mismatch')
  elif not math.isfinite(w) or not 0<=w<=1 or not math.isfinite(d) or abs(d-(w-.25))>1e-14:raise ValueError('invalid state-weight arithmetic')
 print(json.dumps({'status':'pass_offline_state_weight_addendum','rows':len(rows),'unique_bank_state_screens':len(states),'limitation':'Posterior-weighted means cannot be independently recomputed without private historical inputs and forecasts.'},sort_keys=True))
if __name__=='__main__':main()
