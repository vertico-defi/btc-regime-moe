"""Read-only Phase 5A acceptance evidence audit; never asserts overall completion.

Reads only committed receipts, review outputs, source hashes and review ZIPs.
Does not read market observations, fitted parameters or individual trades.
"""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import archive5a
EXPECTED={'annual':108,'contrasts':10,'crossed_cells':27,'daily':39456,'gates':108,'hmm_attempts':9,'hmm_selected':3,'inherited_annual':54,'intervals':30,'linked':36,'new_annual':54,'new_gates':54,'scoring_slopes':108,'upstream_packages':9}

def sha(p):
 if p.is_symlink() or not p.is_file() or p.resolve()!=p:raise ValueError('unsafe/missing file '+str(p))
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(name):return json.loads((ROOT/name).read_text())
def main():
 if sha(ROOT/'PROTOCOL.md')!='d371c6efd9e35d5f0f83e8b388fd958e020ab66fd6c5dd0bdf1bbd7b25feadf6':raise ValueError('protocol identity')
 sc=read('SCIENCE_COMPLETE.json');report=read('REPORT_VERIFIED.json');git=read('GITHUB_VERIFIED.json');done=read('PHASE5A_COMPLETE.json')
 if sc['status']!='pass' or sc['counts']!=EXPECTED or report['status']!='pass' or report['synthetic_only'] is not False:raise ValueError('science or report inventory')
 for name,want in sc['files'].items():
  p=ROOT/name
  if not p.is_relative_to(ROOT) or sha(p)!=want:raise ValueError('scientific receipt dependency changed '+name)
 for name,want in report['files'].items():
  p=ROOT/'review'/name
  if not p.is_relative_to(ROOT/'review') or sha(p)!=want:raise ValueError('report dependency changed '+name)
 for name,want in done['receipts'].items():
  if sha(ROOT/name)!=want:raise ValueError('original final receipt changed '+name)
 if git['status']!='pass' or git['branch']!='main' or set(git['milestones'])!={'implementation','pilot','final_results'}:raise ValueError('original Git milestones')
 reportfig=set((ROOT/'review/figures').glob('*.pdf'));wantfig={'information_flow.pdf','decision_reachability.pdf','training_stability.pdf','annual_risk.pdf','linked_wealth.pdf','linked_drawdown.pdf','intervals.pdf'}|{f'matrix_{n}.pdf' for n in ('D0','DH','GA','GN','I')}|{f'{n}_fold{f}.pdf' for n in ('state_profiles','transition','occupancy','uncertainty','expert_state') for f in (1,2,3)}
 if not wantfig.issubset({p.name for p in reportfig}):raise ValueError('required figure inventory')
 rows=read('review/tables/intervals.json');contrasts={r['contrast'] for r in rows}
 if len(rows)!=30 or len(contrasts)!=10 or {(r['contrast'],r['block_days']) for r in rows}!={(n,b) for n in contrasts for b in (3,7,14)}:raise ValueError('statistical contrast inventory')
 primary=next(r for r in rows if r['contrast']=='DH_all' and r['block_days']==7)
 if primary['valid']!=5000 or primary['undefined']!=0:raise ValueError('primary bootstrap support')
 archive=read('forecast_addendum/review/ARCHIVE_VERIFIED.json');z=ROOT/'forecast_addendum/review/phase5a_regime_gate_review_small.zip'
 if archive['status']!='pass_unique_forecast_archive' or archive['sha256']!=sha(z) or archive['bytes']!=z.stat().st_size or archive5a.verify_zip(z)!=archive['members'] or not archive['network_isolated'] or not archive['under_10_MiB'] or len(archive['independent'])!=8:raise ValueError('enhanced archive verification')
 for name,v in archive['independent'].items():
  if not v['status'].startswith('pass'):raise ValueError('offline verifier failed '+name)
 manifest=read('CODE_MANIFEST.json');runner=ROOT/'phase5a_runner'
 for name,want in manifest.items():
  if sha(runner/name)!=want:raise ValueError('original scientific source changed '+name)
 actual={str(p.relative_to(runner)) for p in (runner/'src').iterdir()};expected={n for n in manifest if n.startswith('src/')}
 if actual!=expected:raise ValueError('original source inventory changed')
 missing=not (runner/'src/inspect5a.py').is_file()
 if not missing:raise ValueError('inspect entry point changed; reevaluate audit')
 result={'status':'incomplete_required_inspection_entrypoint','scientific_receipt_files_verified':len(sc['files']),'report_files_verified':len(report['files']),'original_source_files_verified':len(manifest),'counts':sc['counts'],'required_figure_count':len(wantfig),'original_git_milestones':{k:v['commit'] for k,v in git['milestones'].items()},'primary_7_day':{k:primary[k] for k in ('estimate','lower','upper','valid','undefined')},'review_archive_sha256':archive['sha256'],'review_archive_bytes':archive['bytes'],'review_archive_members':archive['members'],'review_offline_checks':len(archive['independent']),'original_entrypoint_available':False,'independent_review_limitations':'Private source prices, labels, fitted models and individual account ledgers are not included.'}
 print(json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':main()
