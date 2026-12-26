"""Prepare authenticated, purged pre-evaluation labels without fitting models."""
import hashlib,json,os,sys,tempfile
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import numpy as np
from context5b import Context
ctx=Context();P4A=ROOT.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';SRC=P4A/'phase4a_runner/src';STOP=1767225600000;PURGE=600200

def sha(p):
 if p.is_symlink() or not p.is_file() or p.resolve()!=p:raise ValueError('unsafe/missing input '+str(p))
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def ms(y,m):return int(datetime(y,m,1,tzinfo=timezone.utc).timestamp()*1000)
def put(path,data):
 fd,tmp=tempfile.mkstemp(prefix='.pending-',dir=path.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.link(tmp,path)
 finally:Path(tmp).unlink(missing_ok=True)
def main():
 p=ROOT/'receipts/signal_extraction.json';r=json.loads(p.read_text())
 if r.get('status')!='pass_preliminary_signal_extraction' or r.get('rows')!=2040251:raise ValueError('signal extraction prerequisite')
 parent_manifest=P4A/'CODE_MANIFEST.json'
 if sha(parent_manifest)!='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5':raise ValueError('parent source manifest')
 manifest=json.loads(parent_manifest.read_text());science=json.loads((P4A/'SCIENCE_COMPLETE.json').read_text());support=P4A/'supervised_support.json'
 if sha(support)!=science['files']['supervised_support.json']:raise ValueError('parent supervised support hash')
 for name in ('training_labels4a.py','inputs4a.py'):
  if sha(SRC/name)!=manifest['src/'+name]:raise ValueError('parent reader source changed '+name)
 sys.path.insert(0,str(SRC))
 try:
  import training_labels4a,inputs4a
  if Path(training_labels4a.__file__).resolve()!=SRC/'training_labels4a.py' or Path(inputs4a.__file__).resolve()!=SRC/'inputs4a.py':raise ValueError('unexpected label reader path')
  folder=ROOT/'labels';folder.mkdir(mode=0o700,exist_ok=True);results=[]
  for f in (1,2,3):
   if not ctx.guard():raise RuntimeError('lost resource guard')
   E=ms(2022+f,1);parts=[]
   for y in range(2022,2023+f):
    if y>=2022+f:break
    for month in range(1,13):
     key=f'{y:04d}-{month:02d}';path=ROOT/'features'/f'{key}.npz';rec=json.loads((ROOT/'receipts/features'/f'{key}.json').read_text())
     if sha(path)!=rec['output_sha256'] or rec['implementation_sha256']!=r['implementation_sha256']:raise ValueError('signal month changed '+key)
     with np.load(path,allow_pickle=False) as z:parts.append(z['timestamp'].copy())
   t=np.concatenate(parts)
   if t.dtype!=np.int64 or np.any(np.diff(t)<=0) or np.any(t>=E) or E>STOP:raise ValueError('training clock')
   target=folder/f'fold{f}.npz';receipt=ROOT/'receipts'/f'training_labels_fold{f}.json'
   parent=json.loads(support.read_text())['records'][f-1]
   if target.exists() or receipt.exists():
    if not target.is_file() or target.is_symlink() or not receipt.is_file() or receipt.is_symlink():raise ValueError('uncommitted labels; preserve and inspect fold '+str(f))
    value=json.loads(receipt.read_text())
    if value.get('status')!='pass_pre_evaluation_label_join' or value.get('fold')!=f or value.get('label_prefix_sha256')!=parent['prefix_sha256'] or value.get('label_prefix_bytes')!=parent['prefix_bytes'] or value.get('support_sha256')!=sha(support) or value.get('signal_extraction_sha256')!=sha(p) or value.get('output_sha256')!=sha(target) or value.get('E_outcomes_accessed') is not False:raise ValueError('committed labels changed fold '+str(f))
    with np.load(target,allow_pickle=False) as z:
     ts=z['timestamp'];observed=z['observed'];outcome=z['outcome']
     expected_t=t[(t>=ms(2022,1))&(t+PURGE<E)]
     if not np.array_equal(ts,expected_t) or observed.shape!=ts.shape or outcome.shape!=ts.shape:raise ValueError('resumed label clock')
     for name,expected in parent['common_training_support'].items():
      mask=z[name];upper=int(np.sum(mask&observed&(outcome==1)));lower=int(np.sum(mask&observed&(outcome==2)))
      if {'upper':upper,'lower':lower,'hits':upper+lower,'purged_eligible':int(mask.sum())}!=expected:raise ValueError('resumed support changed '+name)
    results.append(value);print(json.dumps({'stage':'training_labels','fold':f,'state':'verified_existing'}),flush=True);continue
   labels=training_labels4a.training_labels(t,ms(2022,1),E,E);ts=labels['timestamp'];observed=labels['observed'];outcome=labels['outcome']
   if labels['prefix_sha256']!=parent['prefix_sha256'] or labels['prefix_bytes']!=parent['prefix_bytes']:raise ValueError('bounded training prefix differs fold '+str(f))
   Alo=ms(2022,1);Ahi=ms(2021+f,8);Blo=Ahi;Bhi=ms(2021+f,11);Clo=Bhi;Chi=E;Acut=Alo+(Ahi-Alo)*85//100;Bcut=Blo+(Bhi-Blo)*85//100
   masks={name:(ts>=lo)&(ts+PURGE<hi) for name,lo,hi in (('A_fit',Alo,Acut),('A_validation',Acut,Ahi),('B_fit',Blo,Bcut),('B_validation',Bcut,Bhi),('C',Clo,Chi))}
   for name,mask in masks.items():
    upper=int(np.sum(mask&observed&(outcome==1)));lower=int(np.sum(mask&observed&(outcome==2)));expected=parent['common_training_support'][name]
    if {'upper':upper,'lower':lower,'hits':upper+lower,'purged_eligible':int(mask.sum())}!=expected:raise ValueError('support mismatch fold '+str(f)+' '+name)
   fd,tmp=tempfile.mkstemp(prefix='.labels-',suffix='.npz',dir=folder)
   try:
    with os.fdopen(fd,'wb') as out:np.savez_compressed(out,timestamp=ts,observed=observed,outcome=outcome,**masks);out.flush();os.fsync(out.fileno())
    os.link(tmp,target)
   finally:Path(tmp).unlink(missing_ok=True)
   value={'status':'pass_pre_evaluation_label_join','fold':f,'label_prefix_sha256':labels['prefix_sha256'],'label_prefix_bytes':labels['prefix_bytes'],'support_sha256':sha(support),'signal_extraction_sha256':sha(p),'output_sha256':sha(target),'E_outcomes_accessed':False,'rows':len(ts)}
   put(receipt,(json.dumps(value,sort_keys=True,indent=2)+'\n').encode());results.append(value);print(json.dumps({'stage':'training_labels','fold':f,'rows':len(ts),'E_outcomes_accessed':False}),flush=True)
 finally:sys.path.remove(str(SRC))
 final=ROOT/'receipts/training_labels.json';summary={'status':'pass_pre_evaluation_label_joins','folds':3,'receipts':[sha(ROOT/'receipts'/f'training_labels_fold{i}.json') for i in (1,2,3)],'independent_grid_audit':'pending'}
 if final.exists():
  if final.is_symlink() or json.loads(final.read_text())!=summary:raise ValueError('label summary changed')
 else:put(final,(json.dumps(summary,sort_keys=True,indent=2)+'\n').encode())
if __name__=='__main__':main()
