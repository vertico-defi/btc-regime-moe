"""Verify all consumed Phase 1B local artifacts against archived manifest."""
from pathlib import Path
import hashlib,json,zipfile,os,csv
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe_phase1b_20261219';A=P.parent/'gate_hierarchical_moe';zpath=B/'phase1b_review.zip'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
with zipfile.ZipFile(zpath) as z: manifest=json.loads(z.read('MANIFEST.json'))
want=[]
for m in manifest:
 n=m['path']
 if n in ('RUN_MANIFEST.json','gate_training.py','pilot_pipeline.py','report_phase1b.py','phase1b.py','logs/production.log','review/metrics.csv','review/daily_returns.csv') or n.startswith('results/outcomes/') or (n.startswith('runs/fold') and (n.endswith('.npz') or n.endswith('.json') or n.endswith('.pt'))):want.append(m)
rows=[]
for n,m in enumerate(want):
 p=B/m['path'];actual=sha(p);rows.append({'path':m['path'],'bytes':p.stat().st_size,'expected_sha256':m['sha256'],'actual_sha256':actual,'match':actual==m['sha256']})
 if n%50==0:print('HASH_PROGRESS',n,'/',len(want),flush=True)
bad=[x for x in rows if not x['match']];print('HASH_MISMATCHES',json.dumps(bad),flush=True)
for x in bad:
 if x['path']!='logs/production.log':raise AssertionError('unexpected changed member '+x['path'])
 with zipfile.ZipFile(zpath) as z:old=z.read(x['path'])
 now=(B/x['path']).read_bytes()
 if not now.startswith(old):raise AssertionError('log is not an append-only extension')
 x['explanation']='Archived log is an exact prefix; only archive verification and completion lines were appended after packaging.';x['archive_prefix_bytes']=len(old);x['local_bytes']=len(now)
(P/'results/hash_mismatches.json').write_text(json.dumps(bad,indent=2))
run=json.loads((B/'RUN_MANIFEST.json').read_text());base=[]
for path,expected in run['files'].items():
 p=Path(path);actual=sha(p);base.append({'absolute_path':path,'expected_sha256':expected,'actual_sha256':actual,'match':actual==expected})
assert all(x['match'] for x in base)
archive_hash=sha(zpath);expected='9b68f8881d8e7319124c1fcebaf7985b9b3ab2273fca43b16c84a5002d975922';assert archive_hash==expected
with (P/'results/consumed_hashes.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),extrasaction='ignore');w.writeheader();w.writerows(rows)
(P/'results/hash_summary.json').write_text(json.dumps({'phase1b_consumed_count':len(rows),'frozen_dependency_count':len(base),'all_match_except_explained_appended_log':True,'archive_sha256':archive_hash,'phase1_frozen_dependencies':base},indent=2));print('ALL_HASHES_PASS',len(rows),len(base),archive_hash,flush=True)
