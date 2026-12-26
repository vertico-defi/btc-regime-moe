"""Resumable authenticated pre-2026 signal extraction; no labels or model fitting."""
import hashlib,json,os,tempfile,sys
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import numpy as np
import models5b
from context5b import Context
ctx=Context();P4A=ROOT.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';PIN='4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37'
def sha(p):
 if p.is_symlink() or not p.is_file() or p.resolve()!=p:raise ValueError('unsafe/missing input '+str(p))
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def ms(y,m):return int(datetime(y,m,1,tzinfo=timezone.utc).timestamp()*1000)
def write_once(path,data):
 fd,tmp=tempfile.mkstemp(prefix='.pending-',dir=path.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.link(tmp,path)
 finally:Path(tmp).unlink(missing_ok=True)
def main():
 pre=ROOT/'receipts/parent_preflight.json'
 if not pre.is_file() or json.loads(pre.read_text()).get('status')!='pass_parent_provenance_and_control_only' or sha(P4A/'DESIGN_FROZEN.json')!=PIN:raise ValueError('preflight or source design missing')
 design=json.loads((P4A/'DESIGN_FROZEN.json').read_text());source_sha=sha(HERE/'models5b.py');folder=ROOT/'features';receipt=ROOT/'receipts/features';folder.mkdir(mode=0o700,exist_ok=True);receipt.mkdir(mode=0o700,exist_ok=True);counts={};previous=None
 for y in range(2022,2026):
  for month in range(1,13):
   if not ctx.guard():raise RuntimeError('lost resource guard')
   key=f'{y:04d}-{month:02d}';src=P4A/'features'/f'{key}.npz';out=folder/f'{key}.npz';rec=receipt/f'{key}.json';want=design['feature_months'][key]
   if sha(src)!=want:raise ValueError('parent feature hash '+key)
   if rec.exists():
    obj=json.loads(rec.read_text())
    if obj.get('status')!='verified' or obj.get('source_sha256')!=want or obj.get('implementation_sha256')!=source_sha or sha(out)!=obj.get('output_sha256'):raise ValueError('committed signal artifact changed '+key)
    with np.load(out,allow_pickle=False) as z:t=z['timestamp'];shapes=[z[f'signal_fold{f}'].shape for f in (1,2,3)]
   else:
    if out.exists() or out.is_symlink():raise ValueError('uncommitted output exists; preserve and inspect '+key)
    with np.load(src,allow_pickle=False) as z:
     t=z['selected_timestamp'];u=z['U'];l=z['L'];signals=[]
     if t.dtype!=np.int64 or t.ndim!=1 or u.shape!=(len(t),8) or l.shape!=(len(t),8) or not np.isfinite(u).all() or not np.isfinite(l).all():raise ValueError('feature dimensions '+key)
     for f in (1,2,3):
      x=z[f'X_fold{f}'];h=z[f'h_fold{f}']
      if x.shape!=(len(t),9) or h.shape!=(len(t),5) or not np.array_equal(x[:,4:],h):raise ValueError('fold feature alignment '+key)
      signals.append(models5b.signals(x,u,l))
    shapes=[v.shape for v in signals]
    if any(v!=(len(t),6) for v in shapes):raise ValueError('signal shape '+key)
    fd,tmp=tempfile.mkstemp(prefix='.signals-',suffix='.npz',dir=folder)
    try:
     with os.fdopen(fd,'wb') as f:np.savez_compressed(f,timestamp=t,signal_fold1=signals[0],signal_fold2=signals[1],signal_fold3=signals[2]);f.flush();os.fsync(f.fileno())
     os.link(tmp,out)
    finally:Path(tmp).unlink(missing_ok=True)
    obj={'status':'verified','month':key,'source_sha256':want,'implementation_sha256':source_sha,'output_sha256':sha(out),'rows':len(t)};write_once(rec,(json.dumps(obj,sort_keys=True)+'\n').encode())
   end=ms(y+1,1) if month==12 else ms(y,month+1)
   if len(t)==0 or shapes!=[(len(t),6)]*3 or np.any(t<ms(y,month)) or np.any(t>=end) or np.any(t>=1767225600000) or np.any(t%60000) or np.any(np.diff(t)<=0) or (previous is not None and t[0]<=previous):raise ValueError('invalid monthly clock '+key)
   previous=int(t[-1]);counts[str(y)]=counts.get(str(y),0)+len(t);print(json.dumps({'stage':'features','month':key,'rows':len(t),'year_rows':counts[str(y)]}),flush=True)
 if counts!={'2022':494461,'2023':516535,'2024':506530,'2025':522725}:raise ValueError('calendar support mismatch '+str(counts))
 result={'status':'pass_preliminary_signal_extraction','scope':'causal signals only; independent grid audit and label joins remain required','month_count':48,'annual_rows':counts,'rows':sum(counts.values()),'implementation_sha256':source_sha,'no_model_fits':True}
 final=ROOT/'receipts/signal_extraction.json'
 if final.exists():
  if final.is_symlink() or json.loads(final.read_text())!=result:raise ValueError('signal extraction receipt changed')
 else:write_once(final,(json.dumps(result,sort_keys=True,indent=2)+'\n').encode())
 print(json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':main()
