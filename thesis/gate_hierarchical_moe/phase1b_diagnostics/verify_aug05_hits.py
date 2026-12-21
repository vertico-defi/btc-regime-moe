"""Verify all 5-Aug-2024 hit triggers against Decimal source and prior grid."""
from pathlib import Path
import sys,json,datetime as dt
import numpy as np
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe_phase1b_20261219';A=P.parent/'gate_hierarchical_moe';sys.path.insert(0,str(A));from decimal_midpoint import DecimalMidpoint
start=int(dt.datetime(2024,8,5,tzinfo=dt.timezone.utc).timestamp()*10);end=start+864000;base=16250976000;x=np.memmap(P/'../../studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64');pairs={};timeouts=set();gaps=set()
for p in sorted((B/'runs').glob('fold2_seed*/budget50/*_calibrated_replay.json')):
 r=json.loads(p.read_text())
 for q in r['trades']:
  e=int(q['entry_slot']);z=int(q['exit_slot']);
  if not (start<=e<end or start<=z<end):continue
  if q['reason']=='hit':pairs[(e,z-1)]=q
  elif q['reason']=='timeout':assert z==e+6001;timeouts.add((e,z))
  else:gaps.add((e,z))
source=DecimalMidpoint(max_groups=8);checked=0
for (entry,trigger),trade in sorted(pairs.items(),key=lambda z:z[0][1]):
 direction=source.direction(entry*100,trigger*100);assert direction in (-1,1),(entry,trigger);anchor=x[entry-base];v=np.asarray(x[entry+1-base:trigger-base]);assert np.isfinite(v).all();assert (v<anchor*1.005+1e-10).all() and (v>anchor*.995-1e-10).all();checked+=1
 if checked%100==0:print('TRIGGERS_CHECKED',checked,'/',len(pairs),flush=True)
(P/'results/aug05_trigger_verification.json').write_text(json.dumps({'unique_exact_source_hit_triggers':checked,'unique_timeout_pairs':len(timeouts),'unique_gap_pairs':len(gaps),'all_first_hit_grid_checks_pass':True,'note':'Earlier grid values checked with numerical tolerance; exact trigger compared using Decimal bid and ask.'},indent=2));print('AUG05_TRIGGER_PASS',checked,'timeouts',len(timeouts),'gaps',len(gaps),flush=True)
