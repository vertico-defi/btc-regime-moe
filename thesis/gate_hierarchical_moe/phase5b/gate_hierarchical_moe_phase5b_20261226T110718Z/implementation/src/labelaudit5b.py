"""Independently recheck 256 bounded A/B first-hit labels per fold."""
import hashlib,json,os,sys,tempfile
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import numpy as np
from context5b import Context
ctx=Context();P4A=ROOT.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';SRC=P4A/'phase4a_runner/src'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def put(path,value):
 data=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode();fd,tmp=tempfile.mkstemp(prefix='.audit-',dir=path.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.link(tmp,path)
 finally:Path(tmp).unlink(missing_ok=True)
def first_hit(prices,t,decimal):
 p=np.asarray(prices,dtype=np.float64)
 if p.shape!=(6002,) or not np.isfinite(p[1]) or p[1]<=0:return None
 a=float(p[1]);upper=a*1.005;lower=a*.995
 for i in range(2,6002):
  x=float(p[i])
  if not np.isfinite(x) or x<=0:return None
  tol=8*np.finfo(float).eps*max(a,x);direction=decimal.direction(int(t+100),int(t+i*100)) if abs(x-upper)<=tol or abs(x-lower)<=tol else int(x>upper)-int(x<lower)
  if direction:return 1 if direction>0 else 2
 return 0
def choose(ts,observed,outcome,mask,rng):
 pool=np.flatnonzero(mask)
 if len(pool)<64:raise ValueError('insufficient audit support')
 first=datetime.fromtimestamp(int(ts[pool[0]])/1000,timezone.utc);end=int(datetime(first.year+(first.month==12),1 if first.month==12 else first.month+1,1,tzinfo=timezone.utc).timestamp()*1000);pool=pool[ts[pool]<end]
 if len(pool)<64:raise ValueError('insufficient first-month sample')
 groups=[pool[observed[pool]&(outcome[pool]==v)] for v in (0,1,2)]+[pool[~observed[pool]]];picked=set()
 for group in groups:
  if len(group):picked.update(map(int,rng.choice(group,size=min(16,len(group)),replace=False)))
 remaining=np.array([i for i in pool if int(i) not in picked],dtype=np.int64)
 if len(picked)<64:picked.update(map(int,rng.choice(remaining,size=64-len(picked),replace=False)))
 if len(picked)!=64:raise ValueError('audit sample size')
 return sorted(picked)
def main():
 p4manifest=P4A/'CODE_MANIFEST.json'
 if sha(p4manifest)!='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5':raise ValueError('parent manifest')
 manifest=json.loads(p4manifest.read_text())
 for n in ('grid4a.py','decimal4a.py','inputs4a.py'):
  if sha(SRC/n)!=manifest['src/'+n]:raise ValueError('parent reader source changed '+n)
 sys.path.insert(0,str(SRC))
 try:
  import grid4a,decimal4a,inputs4a
  for mod in (grid4a,decimal4a,inputs4a):
   if Path(mod.__file__).resolve()!=SRC/(mod.__name__+'.py'):raise ValueError('wrong reader module')
  grid=grid4a.Grid();decimal=decimal4a.DecimalMidpoint();rng=np.random.default_rng(20261219);results=[]
  for fold in (1,2,3):
   source=ROOT/'labels'/f'fold{fold}.npz';label_receipt=ROOT/'receipts'/f'training_labels_fold{fold}.json';lr=json.loads(label_receipt.read_text());dest=ROOT/'receipts'/f'label_audit_fold{fold}.json'
   if sha(source)!=lr['output_sha256']:raise ValueError('label source changed')
   with np.load(source,allow_pickle=False) as z:t=z['timestamp'];observed=z['observed'];outcome=z['outcome'];masks={n:z[n].copy() for n in ('A_fit','A_validation','B_fit','B_validation')}
   selected=[]
   for name in ('A_fit','A_validation','B_fit','B_validation'):selected+=choose(t,observed,outcome,masks[name],rng)
   if len(selected)!=256 or len(set(selected))!=256:raise ValueError('audit origin inventory')
   if dest.exists():
    obj=json.loads(dest.read_text())
    if obj.get('status')!='pass_bounded_label_audit' or obj.get('label_sha256')!=sha(source) or obj.get('source_sha256')!=sha(Path(__file__)) or obj.get('sample_digest')!=hashlib.sha256(np.asarray(t[selected],dtype='<i8').tobytes()).hexdigest():raise ValueError('committed audit changed')
    results.append(obj);continue
   counts={'upper':0,'lower':0,'neither':0,'censored':0}
   for j,i in enumerate(selected):
    if not ctx.guard():raise RuntimeError('lost resource guard')
    origin=int(t[i]);answer=first_hit(grid.read(origin,origin+600200),origin,decimal)
    if (answer is not None)!=bool(observed[i]) or (answer is not None and answer!=int(outcome[i])):raise ValueError('label mismatch fold '+str(fold)+' origin '+str(origin))
    counts['censored' if answer is None else ('neither','upper','lower')[answer]]+=1
    if (j+1)%64==0:print(json.dumps({'stage':'bounded_label_audit','fold':fold,'checked':j+1,'total':256}),flush=True)
   obj={'status':'pass_bounded_label_audit','fold':fold,'checked':256,'categories':counts,'label_sha256':sha(source),'source_sha256':sha(Path(__file__)),'sample_digest':hashlib.sha256(np.asarray(t[selected],dtype='<i8').tobytes()).hexdigest(),'evaluation_outcomes_accessed':False};put(dest,obj);results.append(obj)
 finally:sys.path.remove(str(SRC))
 out={'status':'pass_bounded_label_audits','folds':3,'checked':sum(x['checked'] for x in results),'receipts':[sha(ROOT/'receipts'/f'label_audit_fold{i}.json') for i in (1,2,3)],'evaluation_outcomes_accessed':False};p=ROOT/'receipts/label_audit.json'
 if p.exists():
  if json.loads(p.read_text())!=out:raise ValueError('label audit summary changed')
 else:put(p,out)
 print(json.dumps(out,sort_keys=True),flush=True)
if __name__=='__main__':main()
