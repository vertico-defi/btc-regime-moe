"""Synthetic checks for unique-bank routing and forecast summaries."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import diagnostics5a as d

def main():
 x=d.distribution([.1,.2,.3]);assert x['count']==3 and abs(x['mean']-.2)<1e-14 and abs(x['quantiles']['median']-.2)<1e-14
 assert d.distribution([])['mean'] is None
 rows=[{'fold':f,'upstream_seed':e,'gate_seed':g,'arm':a,'eligible':10,'p20':8,'reachable':4,'both_sides':2,'threshold_only':1,'actual_changed':1} for f in (1,2,3) for e in (42,43,44) for g in (42,43,44) for a in ('A','N')]
 out=d.unique_routing(rows);assert len(out)==9 and all(r['actual_changed_calls_across_comparisons']==6 for r in out)
 rows[0]['p20']=7
 try:d.unique_routing(rows)
 except ValueError:pass
 else:raise AssertionError('inconsistent upstream denominator accepted')
 print('unique forecast diagnostic synthetic checks PASS')
if __name__=='__main__':main()
