"""Compare a bounded unchanged 1F pilot trace through the Phase 2 adapter."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
import engine
from replay_adapter import replay_arrays
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';F=ROOT/'experiments/gate_hierarchical_moe_phase1f_20261220T173246Z';BASE=1625097600000;STOP=1767225600000

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 receipt=json.loads((F/'ARCHIVE_VERIFIED.json').read_text());cfg=F/'CONFIG_FROZEN.json';assert sha(cfg)==receipt['fingerprint'];prov=F/'review/provenance.json';assert sha(prov)==json.loads(cfg.read_text())['provenance_sha'];source=json.loads(prov.read_text())['sources'];resolverpath=A/'decimal_midpoint.py';assert sha(resolverpath)==source[resolverpath.relative_to(ROOT).as_posix()];sys.path.insert(1,str(A));import decimal_midpoint
 assert Path(decimal_midpoint.__file__).resolve()==resolverpath.resolve();resolver=decimal_midpoint.DecimalMidpoint()
 def exact(x,y):
  if not (BASE<=x<y<STOP):raise ValueError('decimal lookup outside boundary')
  return resolver.direction(x,y)
 old,tr=engine.read_path(F/'pilot/00_P2',(1,42,'00','P2'),receipt['fingerprint']);lo=int(old['start']);hi=int(old['end']);guard=int(old['guard_end']);assert lo<hi<=guard<=STOP;grid=np.memmap(ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64',offset=(lo-BASE)//100*8,shape=((hi-lo)//100,));transform=A/'runs/phase1/fold1_seed42/transforms.json';assert sha(transform)==source[transform.relative_to(ROOT).as_posix()];cut=json.loads(transform.read_text())['training_hit_prevalence'];r,new=replay_arrays(1,42,'P2',tr['timestamp'],tr['B'],tr['direction'],tr['group'],grid,cut,lo,hi,guard,exact,pilot=True)
 for k in tr:assert np.array_equal(tr[k],new[k]),k
 for k in ('trades','events','daily_returns','turnover','equity','minimum_equity','maximum_equity','group_stats','cash_recovered_days'):assert engine.clean(old[k])==engine.clean(r[k]),k
 out={'status':'pass','reference':'1F saved 00/P2 pilot','start_ms':lo,'end_ms':hi,'year_guard_ms':guard,'trace_columns':sorted(tr),'trade_count':len(r['trades']),'account_and_trace_match':True,'no_new_E_performance_inspected':True};(P/'review/adapter_reference.json').write_text(json.dumps(out,indent=2)+'\n');print('ADAPTER_REFERENCE_PASS',len(r['trades']),flush=True)
if __name__=='__main__':main()
