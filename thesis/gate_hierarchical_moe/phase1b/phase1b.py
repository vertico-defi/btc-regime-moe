#!/usr/bin/env python3
"""Phase 1B local audit entry point; no access to reserved dates."""
import argparse, csv, datetime as dt, hashlib, json, math, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/'gate_hierarchical_moe'

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()

def verify():
 manifest=json.loads((BASE/'RUN_MANIFEST.json').read_text());errors=[]
 for name,want in manifest['files'].items():
  p=BASE/name
  if not p.exists() or sha(p)!=want:errors.append(name)
 out={'phase1_manifest_sha256':sha(BASE/'RUN_MANIFEST.json'),'phase1b_protocol_sha256':sha(ROOT/'PROTOCOL_SOURCE.md'),'checked_files':len(manifest['files']),'failed':errors,'note':'split_manifest.json marked proposed, but its exact SHA-256 is present in the frozen pre-training manifest and was consumed by run_full.py; confirm chronology from code and log.'}
 (ROOT/'results/provenance_check.json').write_text(json.dumps(out,indent=2));print(json.dumps(out),flush=True)
 if errors:raise RuntimeError('Phase 1 frozen inputs or code differ: '+str(errors))

def cash_audit():
 paths=sorted((BASE/'runs/phase1').glob('fold*_seed*/*_arm*.json'));assert len(paths)==126,len(paths)
 rows=[];bad=[];invalid_days=set();fixed_rows=0
 for p in paths:
  d=json.loads(p.read_text());marks={int(k):float(v) for k,v in d['utc_boundary_equity'].items()};valid={int(k):bool(v) for k,v in d['utc_boundary_valid'].items()};trades=d['trades'];assert d['complete'];assert abs(1+sum(float(t['pnl']) for t in trades)-float(d['equity']))<1e-8
  repaired={}
  for day,price_valid in valid.items():
   if price_valid:continue
   slot=day*864000;holding=[t for t in trades if t['entry_slot']<slot<=t['exit_slot']]
   if holding:
    bad.append({'path':str(p),'day':day,'reason':'position open at invalid boundary'});continue
   cash=1+sum(float(t['pnl']) for t in trades if t['exit_slot']<slot)
   if not math.isclose(cash,marks[day],abs_tol=1e-8,rel_tol=1e-8):bad.append({'path':str(p),'day':day,'reason':'cash reconciliation','cash':cash,'reported':marks[day]});continue
   repaired[day]=cash;invalid_days.add(day)
  for day in sorted(marks):
   if day+1 not in marks:continue
   x=marks[day] if valid[day] else repaired.get(day);y=marks[day+1] if valid[day+1] else repaired.get(day+1)
   r=y/x-1 if x is not None and y is not None and x>0 else None
   if not valid[day] or not valid[day+1]:fixed_rows+=r is not None
   rows.append({'fold':d['fold'],'seed':d['seed'],'arm':d['arm'],'replay':d['mode'],'date':(dt.date(1970,1,1)+dt.timedelta(days=day)).isoformat(),'daily_return':r,'original_start_quote_valid':valid[day],'original_end_quote_valid':valid[day+1],'start_cash_recovered':day in repaired,'end_cash_recovered':day+1 in repaired})
 with (ROOT/'results/daily_cash_reconciled.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 summary={'replays':len(paths),'daily_rows':len(rows),'unique_invalid_midnights':[str(dt.date(1970,1,1)+dt.timedelta(days=d)) for d in sorted(invalid_days)],'recovered_flat_boundaries':sum(r['start_cash_recovered'] for r in rows),'repaired_daily_rows':fixed_rows,'unresolved':bad,'ledger_reconciliation':'terminal equity = initial cash plus closed-position pnl, tolerance 1e-8'}
 (ROOT/'results/cash_audit.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)
 if bad:raise RuntimeError('unresolved invalid boundary')

def main():
 p=argparse.ArgumentParser();p.add_argument('stage',choices=('verify','cash-audit'));a=p.parse_args();{'verify':verify,'cash-audit':cash_audit}[a.stage]()
if __name__=='__main__':main()
