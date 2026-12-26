"""Authenticate saved review bundles and reproduce the annual indexing defect."""
import hashlib,io,json,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import numpy as np,archive5a
from worker5a import Context
ctx=Context()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
expected={'PROTOCOL_CORRECTION.md':'85b1780ce9410712d1240c912eaa537e71c0c871bd59874ba1acb859e21103d4','phase5a_regime_gate_review_small.zip':'87f56a28a6a940cafff094e5ef2ec8213328c94f3bb2935e62388cbfef1f7820','synthesis_v2/review/phase5a_regime_gate_review_small.zip':'f2fbe7f7bf82e7f17dd4d17424a707d1bc316ef39f1b69c8932f5aa7ec1b05e6','review/numeric/canonical.npz':'766b4501c80f55a7fcaf4db4af9de496614ce5e9b1399c16320787498e2c7944','DESIGN_FROZEN.json':'54c2b5da917c6bd0b1be1d1ae61b229ebadfe2c595d1b8b99248bf7ffc402cd9','phase5a_runner/src/report5a.py':'bf20a439d16f8f7173dc4a013e038c7a41355838575331d4cafa0692bab40c06','review/tables/annual_metrics.json':'efb2db929b399af20246e366d8e6c8707afca124d796f6691c2be91cf9cb3313'}
for n,h in expected.items():
 p=HERE/n if n=='PROTOCOL_CORRECTION.md' else ROOT/n
 if p.is_symlink() or not p.is_file() or sha(p)!=h:raise ValueError('source authentication failed '+n)
 if not ctx.guard():raise RuntimeError('guard lost')
reference=(ROOT/'review/numeric/canonical.npz').read_bytes();members=[]
for n,size,count in [('phase5a_regime_gate_review_small.zip',1231852,145),('synthesis_v2/review/phase5a_regime_gate_review_small.zip',1679300,225)]:
 p=ROOT/n
 if p.stat().st_size!=size or archive5a.verify_zip(p)!=count:raise ValueError('ZIP inventory '+n)
 with zipfile.ZipFile(p) as z:
  found=[x for x in z.namelist() if x.endswith('numeric/canonical.npz')]
  if len(found)!=1 or z.read(found[0])!=reference:raise ValueError('ZIP numerical content mismatch '+n)
 members.append(count)
with np.load(io.BytesIO(reference),allow_pickle=False) as z:dates=z['dates'];daily=z['daily'];ext=z['extrema']
if daily.shape!=(1096,3,3,2,2) or ext.shape!=(3,3,3,2,2,5) or not np.array_equal(dates.astype(str),np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]').astype(str)) or not np.isfinite(daily).all() or np.any(daily<=-1) or not np.isfinite(ext).all():raise ValueError('cube schema')
old=json.loads((ROOT/'review/tables/annual_metrics.json').read_text());by={(x['year'],x['condition'],x['arm']):x for x in old};diff=[];negative=0;max_terminal=0.
for yi,y in enumerate((2023,2024,2025)):
 d=daily[np.char.startswith(dates.astype(str),str(y))]
 for ci,c in enumerate(('X1','X1H')):
  for ai,a in enumerate(('A','N')):
   bad=np.prod(1+d[:,:,ci,ai],axis=0)-1;good=np.prod(1+d[:,:,:,ci,ai],axis=0)-1
   if bad.shape!=(3,2) or good.shape!=(3,3):raise ValueError('unexpected slice shape')
   orig=by[(y,c,a)]['gross_return'];err=abs(float(np.mean(bad))-orig)
   if err>1e-14:raise ValueError('negative control mismatch '+str((y,c,a,err)))
   negative+=1;res=float(np.max(np.abs(1+good-ext[yi,:,:,ci,ai,2])));max_terminal=max(max_terminal,res)
   if res>2e-10:raise ValueError('terminal mismatch')
   diff.append({'year':y,'condition':c,'arm':a,'published':orig,'corrected':float(good.mean()),'delta_pp':float((good.mean()-orig)*100)})
result={'status':'pass_diagnosis_only','source_hashes':expected,'zip_member_counts':members,'canonical_bytes_identical_across_archives':True,'faulty_slice_shape':[3,2],'correct_slice_shape':[3,3],'reproduced_faulty_annual_means':negative,'terminal_wealth_cells_checked':108,'max_terminal_abs_error':max_terminal,'annual_differences':diff,'limitations':'Further independent accounting, bootstrap, inspection and publication checks are required.'}
path=HERE/'DIAGNOSIS.json'
with path.open('x') as out:json.dump(result,out,sort_keys=True,indent=2);out.write('\n')
print(json.dumps(result,sort_keys=True),flush=True)
