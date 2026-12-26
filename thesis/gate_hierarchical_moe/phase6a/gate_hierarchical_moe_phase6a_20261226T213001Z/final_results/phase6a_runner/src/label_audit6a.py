"""Verify bounded pre-evaluation labels and independently recheck hit samples."""
import hashlib,json,os,sys
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));import chronology6a as chronology
EX=ROOT.parent;A=EX/'gate_hierarchical_moe_phase4a_20261224T143203Z';B=EX/'gate_hierarchical_moe_phase5b_20261226T110718Z';SRC=A/'phase4a_runner/src'

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
manifest=A/'CODE_MANIFEST.json'
if sha(manifest)!='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5':raise ValueError('4A manifest mismatch')
m=json.loads(manifest.read_text())
for name in ('grid4a.py','decimal4a.py','inputs4a.py'):
 if sha(SRC/name)!=m['src/'+name]:raise ValueError('bounded reader source mismatch '+name)
sys.path.insert(0,str(SRC));import grid4a,decimal4a,inputs4a
for module in (grid4a,decimal4a,inputs4a):
 if Path(module.__file__).resolve()!=SRC/(module.__name__+'.py'):raise ValueError('unverified reader import')
grid=grid4a.Grid();decimal=decimal4a.DecimalMidpoint();records=[];expected=((35907,6731,8467,567,4893),(68611,3837,2213,1286,2321),(83509,14312,8729,504,7237))
def first_hit(prices,t):
 if prices.shape!=(6002,) or not np.isfinite(prices[1]) or prices[1]<=0:return None
 a=float(prices[1]);upper=a*1.005;lower=a*.995
 for i in range(2,6002):
  x=float(prices[i])
  if not np.isfinite(x) or x<=0:return None
  tol=8*np.finfo(float).eps*max(a,x);direction=decimal.direction(int(t+100),int(t+i*100)) if abs(x-upper)<=tol or abs(x-lower)<=tol else int(x>upper)-int(x<lower)
  if direction:return 1 if direction>0 else 2
 return 0
for fold in (1,2,3):
 file=B/'labels'/f'fold{fold}.npz';rec=json.loads((B/'receipts'/f'training_labels_fold{fold}.json').read_text());end=chronology.partition(fold)['E'][0]
 if rec.get('status')!='pass_pre_evaluation_label_join' or rec.get('E_outcomes_accessed') is not False or rec.get('output_sha256')!=sha(file):raise ValueError('label provenance')
 with np.load(file,allow_pickle=False) as z:t=z['timestamp'];observed=z['observed'];outcome=z['outcome'];masks={n:z[n].copy() for n in ('A_fit','A_validation','B_fit','B_validation','C')}
 if np.any(t>=end) or np.any(t>=chronology.CUTOFF) or np.any(np.diff(t)<=0) or observed.shape!=t.shape or outcome.shape!=t.shape or np.any(observed&~np.isin(outcome,[0,1,2])):raise ValueError('unsafe label clock or observed encoding')
 cohorts=chronology.cohorts(t,fold);hit=observed&np.isin(outcome,(1,2));names=('A_fit','A_validation','B_fit','B_validation','C');counts={name:int(np.count_nonzero(masks[name]&hit)) for name in names}
 for i,name in enumerate(names):
  if not np.array_equal(masks[name],cohorts[name]) or counts[name]!=expected[fold-1][i]:raise ValueError('registered support mismatch fold %d %s %r'%(fold,name,counts[name]))
 if fold==3:
  sel=masks['B_validation']&observed
  if (int(np.sum(sel&(outcome==1))),int(np.sum(sel&(outcome==2))))!=(255,249):raise ValueError('fold 3 validation class mapping')
 indices=[]
 for name in ('A_validation','B_fit'):
  for cls in (1,2):
   candidates=np.flatnonzero(masks[name]&observed&(outcome==cls));
   if len(candidates)<64:raise ValueError('insufficient label sample')
   month=datetime.fromtimestamp(int(t[candidates[0]])/1000,timezone.utc);month_end=chronology.utc(month.year+1,1,1) if month.month==12 else chronology.utc(month.year,month.month+1,1);first=candidates[t[candidates]<month_end]
   if len(first)<64:raise ValueError('insufficient first-month hit sample')
   indices.extend(first[np.unique(np.linspace(0,len(first)-1,64,dtype=np.int64))].tolist())
 if len(indices)!=256 or len(set(indices))!=256:raise ValueError('sample size mismatch')
 for j,i in enumerate(sorted(indices)):
  origin=int(t[i]);result=first_hit(grid.read(origin,origin+600200),origin)
  if result!=int(outcome[i]):raise ValueError('independent first-hit mismatch fold %d index %d'%(fold,i))
  if (j+1)%64==0:print(json.dumps({'stage':'independent_hit_label','fold':fold,'checked':j+1,'total':256}),flush=True)
 records.append({'fold':fold,'support':counts,'W':counts['A_validation']+counts['B_fit'],'sample_count':len(indices),'sample_timestamp_sha256':hashlib.sha256(np.asarray(sorted(int(t[i]) for i in indices),dtype='<i8').tobytes()).hexdigest(),'label_sha256':sha(file)})
result={'status':'pass_pre_evaluation_labels_and_independent_hit_samples','folds':records,'samples_per_fold':256,'evaluation_outcomes_accessed':False,'remaining':'Verify edge fixture coverage and active signal scales; no fitting or evaluation performed.'};path=ROOT/'receipts/LABEL_SAMPLES.json';fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(result),flush=True)
