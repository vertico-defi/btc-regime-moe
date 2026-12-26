"""Independent bounded midpoint and L1 feature checks on 256 origins per fold."""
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
def projection(month):
 p=P4A/'l1_projection'/f'{month}.json';r=json.loads((P4A/'l1_projection'/f'{month}.receipt.json').read_text());a=json.loads((P4A/'l1_projection'/f'{month}.audit.json').read_text())
 if r['status']!='pass_month' or a['status']!='pass_additional_sample' or sha(p)!=r['projection_sha256']:raise ValueError('projection authentication '+month)
 rows=json.loads(p.read_text());out={int(v['utc_ms']):v['row'] for v in rows}
 if len(out)!=len(rows):raise ValueError('duplicate projection key')
 return out
def book(row,t):
 if not row or not row['valid'] or row['duplicate'] or not 0<=t*1000000-int(row['source_ns'])<=2000000000:raise ValueError('invalid quote')
 pb,qb,pa,qa=map(float,row['book'])
 if not (pb>0 and pa>pb and qb>0 and qa>0):raise ValueError('invalid book values')
 mid=(pa+pb)/2;imb=(qb-qa)/(qb+qa);depth=np.log(mid*(qb+qa));spread=1e4*(pa-pb)/mid;micro=(pa*qb+pb*qa)/(qb+qa)
 return np.array([imb,abs(imb),depth,spread,1e4*(micro-mid)/mid]),mid
def reference(x,u,l):
 T,Z,J,R=x[:4];u2,u10,u30,_,growth,_,eff,_=u;imb,_,_,_,_,di,dv,ds=l
 trend=u10*eff if T*u10>0 and u10*u30>0 else 0.;two=np.sqrt(2.)*u2;prior=np.sqrt(10.)*u10-two;along=np.sign(prior)*two;exhaust=-(prior-4*two)/np.sqrt(8.) if abs(prior)>=np.sqrt(8.) and along>=0 and along<abs(prior)/4 else 0.;burst=J*np.tanh(growth) if growth>0 and J*u2>0 and abs(J)>=1 else 0.;prev=imb-di;recovery=np.sign(di)*min(abs(prev),abs(di)) if prev*di<0 and dv>0 and ds<=0 else 0.
 return np.array([trend,R,exhaust,burst,imb,recovery])
def main():
 specpath=ROOT/'receipts/feature_audit_spec.json';spec=json.loads(specpath.read_text())
 if spec['months']!=['2022-01','2023-08','2024-02','2025-12'] or spec['origins_per_month']!=64 or spec['price_abs_tolerance']!=1e-9 or spec['l1_abs_tolerance']!=2e-10 or spec['original_input_abs_tolerance']!=1e-10 or spec['signal_abs_tolerance']!=1e-9:raise ValueError('feature audit specification')
 manifest_path=P4A/'CODE_MANIFEST.json'
 if sha(manifest_path)!='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5':raise ValueError('parent manifest')
 manifest=json.loads(manifest_path.read_text())
 for name in ('grid4a.py','inputs4a.py'):
  if sha(SRC/name)!=manifest['src/'+name]:raise ValueError('parent grid source')
 sys.path.insert(0,str(SRC))
 try:
  import grid4a,inputs4a
  if Path(grid4a.__file__).resolve()!=SRC/'grid4a.py' or Path(inputs4a.__file__).resolve()!=SRC/'inputs4a.py':raise ValueError('wrong grid module')
  grid=grid4a.Grid();design=json.loads((P4A/'DESIGN_FROZEN.json').read_text());records=[]
  for month in spec['months']:
   if not ctx.guard():raise RuntimeError('lost guard')
   source=P4A/'features'/f'{month}.npz';signals=ROOT/'features'/f'{month}.npz';sigrec=json.loads((ROOT/'receipts/features'/f'{month}.json').read_text());out=ROOT/'receipts'/f'feature_audit_{month}.json'
   if sha(source)!=design['feature_months'][month] or sha(signals)!=sigrec['output_sha256']:raise ValueError('monthly input changed')
   if out.exists():
    row=json.loads(out.read_text())
    if row.get('status')!='pass_feature_sample' or row.get('spec_sha256')!=sha(specpath) or row.get('signal_sha256')!=sha(signals):raise ValueError('committed audit changed')
    records.append(row);continue
   y,m=map(int,month.split('-'));previous=f'{y-1:04d}-12' if m==1 else f'{y:04d}-{m-1:02d}';quotes=projection(previous);quotes.update(projection(month))
   with np.load(source,allow_pickle=False) as z:t=z['selected_timestamp'];u=z['U'];l=z['L'];X=[z[f'X_fold{f}'] for f in (1,2,3)]
   with np.load(signals,allow_pickle=False) as z:
    if not np.array_equal(t,z['timestamp']):raise ValueError('signal clock changed')
    S=[z[f'signal_fold{f}'] for f in (1,2,3)]
   indices=np.linspace(0,len(t)-1,64,dtype=np.int64)
   if len(np.unique(indices))!=64:raise ValueError('sample collision')
   maximum={'price':0.,'book':0.,'original':0.,'signal':0.};active=np.zeros((3,6),dtype=int)
   for j,i in enumerate(indices):
    if not ctx.guard():raise RuntimeError('lost guard')
    stamp=int(t[i]);griddata=grid.read(stamp-30*60000,stamp+100);prices=griddata[::600]
    if prices.shape!=(31,) or not np.isfinite(prices).all() or np.any(prices<=0):raise ValueError('invalid sampled price window')
    x=np.log(prices);rr=np.diff(x);v=max(float(np.std(rr)),1e-8);w=np.power(9/11,np.arange(30,dtype=np.float64));r5=np.sqrt(np.mean(rr[-5:]**2));r30=np.sqrt(np.mean(rr**2));q=float(rr@rr);den=float(abs(rr).sum())
    ur=np.array([(x[-1]-x[-1-k])/(np.sqrt(k)*v) for k in (2,10,30)]+[float(w@(x[-1]-x[1:][::-1])/w.sum())/v,np.log(max(r5,1e-8)/max(r30,1e-8)),float(np.sum(rr*np.abs(rr)))/q if q else 0.,abs(float(rr.sum()))/den if den else 0.,(x[-1]-x.max())/v])
    curr,mid=book(quotes.get(stamp),stamp);prev,_=book(quotes.get(stamp-60000),stamp-60000);lr=np.r_[curr,curr[0]-prev[0],curr[2]-prev[2],curr[3]-prev[3]]
    if mid!=prices[-1]:raise ValueError('source midpoint mismatch')
    mean=float(x[:-1].mean());sd=max(float(x[:-1].std()),1e-8);T=(x[-1]-x[-6])/(np.sqrt(5)*v);Z=(x[-1]-mean)/sd;Zp=(x[-2]-mean)/sd;J=rr[-1]/v;R=-Z if abs(Zp)>=1 and Zp*Z>0 and abs(Z)<abs(Zp) else 0.;xr=np.array([T,Z,J,R])
    maximum['price']=max(maximum['price'],float(np.max(np.abs(ur-u[i]))));maximum['book']=max(maximum['book'],float(np.max(np.abs(lr-l[i]))))
    for f in range(3):
     maximum['original']=max(maximum['original'],float(np.max(np.abs(xr-X[f][i,:4]))));ref=reference(X[f][i],u[i],l[i]);actual=S[f][i];maximum['signal']=max(maximum['signal'],float(np.max(np.abs(ref-actual))))
     if not np.array_equal(np.sign(ref),np.sign(actual)):raise ValueError('signal activation or sign mismatch')
     active[f]+=(actual!=0)
    if (j+1)%16==0:print(json.dumps({'stage':'feature_sample','month':month,'checked':j+1,'total':64}),flush=True)
   if maximum['price']>spec['price_abs_tolerance'] or maximum['book']>spec['l1_abs_tolerance'] or maximum['original']>spec['original_input_abs_tolerance'] or maximum['signal']>spec['signal_abs_tolerance']:raise ValueError('sample tolerance exceeded '+month+' '+str(maximum))
   row={'status':'pass_feature_sample','month':month,'checked_per_fold':64,'spec_sha256':sha(specpath),'signal_sha256':sha(signals),'max_absolute_error':maximum,'active_counts':active.tolist(),'bounded_pre_2026':True};put(out,row);records.append(row)
 finally:sys.path.remove(str(SRC))
 result={'status':'pass_independent_feature_samples','folds':3,'checked_per_fold':256,'months':spec['months'],'receipts':[sha(ROOT/'receipts'/f'feature_audit_{m}.json') for m in spec['months']],'tolerances_declared_before_reading':True};p=ROOT/'receipts/feature_audit.json'
 if p.exists():
  if json.loads(p.read_text())!=result:raise ValueError('feature audit summary changed')
 else:put(p,result)
 print(json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':main()
