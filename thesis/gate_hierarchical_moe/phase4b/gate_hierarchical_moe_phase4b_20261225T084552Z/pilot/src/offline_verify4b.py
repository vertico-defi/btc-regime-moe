"""Independent, offline verification of a Phase 4B compact-review archive.

This executable intentionally does not import the production reducers. Its input
contract is documented by review4b.py. It reconstructs linked economics and all
registered paired intervals from the archive's daily cube. It does not recreate
private source prices, labels, checkpoint fits, orders or trade execution.
"""
import json,os,subprocess
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
YEARS=(365,366,365);SEEDS=(42,43,44)
NAMES=('T_off','T_diag','T_all','T_diag_minus_off','row42_excess','column42_excess','pair42_interaction','N_change_off','A_change_off','D1_off','D2_off')+tuple(f'T_{e}_{g}' for e in SEEDS for g in SEEDS)

def check(ok,msg):
 if not ok:raise ValueError(msg)

def sharpe(x,axis):
 mean=np.mean(x,axis=axis);sd=np.std(x,axis=axis,ddof=1)
 with np.errstate(divide='ignore',invalid='ignore'):
  out=np.sqrt(365.)*mean/sd
 return np.where((sd>0)&(np.ptp(x,axis=axis)>0)&np.isfinite(out),out,np.nan)

def contrasts(s):
 # Independent explicit index arithmetic; all leading axes are bootstrap draws.
 a1,n1,a2,n2=(s[...,0,0],s[...,0,1],s[...,1,0],s[...,1,1])
 d1=n1-a1;d2=n2-a2;t=d2-d1
 off=np.stack([t[...,i,j] for i in range(3) for j in range(3) if i!=j],axis=-1).mean(-1)
 diag=np.stack([t[...,i,i] for i in range(3)],axis=-1).mean(-1)
 row=np.mean(t,axis=-1);col=np.mean(t,axis=-2)
 pair=t[...,0,0]-(t[...,0,1]+t[...,0,2])/2-(t[...,1,0]+t[...,2,0])/2+np.mean(t[...,1:,1:],axis=(-2,-1))
 def offmean(v):return np.stack([v[...,i,j] for i in range(3) for j in range(3) if i!=j],axis=-1).mean(-1)
 ans=[off,diag,np.mean(t,axis=(-2,-1)),diag-off,row[...,0]-np.mean(row[...,1:],axis=-1),col[...,0]-np.mean(col[...,1:],axis=-1),pair,offmean(n2-n1),offmean(a2-a1),offmean(d1),offmean(d2)]
 return np.stack(ans+[t[...,i,j] for i in range(3) for j in range(3)],axis=-1)

def close(a,b,tol):
 if a is None or b is None:return a is None and b is None
 return np.isfinite(a) and np.isfinite(b) and abs(float(a)-float(b))<=tol

def run():
 parent=os.environ.get('PHASE4B_PARENT_NETNS')
 check(parent and os.readlink('/proc/self/ns/net')!=parent,'network isolation not established')
 with np.load(ROOT/'numeric/canonical.npz',allow_pickle=False) as z:
  check(set(z.files)=={'daily','extrema','dates'},'numeric fields')
  x=z['daily'];ext=z['extrema'];dates=z['dates']
 check(x.shape==(1096,3,3,2,2) and x.dtype==np.float64 and np.isfinite(x).all() and (x>-1).all(),'daily cube')
 check(ext.shape==(3,3,3,2,2,5) and ext.dtype==np.float64 and np.isfinite(ext).all(),'annual extrema')
 want=np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]').astype('U10')
 check(np.array_equal(dates,want),'dates')
 summaries=json.loads((ROOT/'review/tables/linked_metrics.json').read_text());check(isinstance(summaries,list) and len(summaries)==36,'linked registry')
 seen=set();capital=np.ones((3,3,2,2));peak=capital.copy();dd=np.zeros_like(capital)
 for i,arr in enumerate(ext):
  lo,hi,end,within,turn=np.moveaxis(arr,-1,0)
  check(np.all((lo>0)&(hi>=lo)&(end>0)&(within>=0)&(within<1)&(turn>=0)),'annual extrema range')
  y=x[sum(YEARS[:i]):sum(YEARS[:i+1])];wealth=np.concatenate((np.ones((1,3,3,2,2)),np.cumprod(1+y,axis=0)))
  check(np.allclose(wealth[-1],end,rtol=0,atol=2e-10),'annual end')
  check(np.all(lo<=wealth.min(axis=0)+2e-10) and np.all(hi>=wealth.max(axis=0)-2e-10),'annual extrema')
  check(np.all(within+2e-10>=np.max(1-wealth/np.maximum.accumulate(wealth,axis=0),axis=0)),'intraday drawdown')
  dd=np.maximum.reduce((dd,within,1-capital*lo/peak));peak=np.maximum(peak,capital*hi);capital*=end
 gross=np.prod(1+x,axis=0)-1;check(np.allclose(gross,capital-1,rtol=0,atol=2e-10),'linked compounding')
 sh=sharpe(x,0);turn=ext[...,4].sum(axis=0)
 for row in summaries:
  key=(row['e'],row['g'],row['condition'],row['arm']);check(key not in seen,'duplicate linked key');seen.add(key)
  check(key[0] in SEEDS and key[1] in SEEDS and key[2] in ('X1','X2') and key[3] in ('A','N'),'bad linked key')
  i=(SEEDS.index(key[0]),SEEDS.index(key[1]),('X1','X2').index(key[2]),('A','N').index(key[3]))
  for name,arr in [('gross_return',gross),('sharpe',sh),('max_drawdown',dd),('turnover',turn)]:
   actual=float(arr[i]) if np.isfinite(arr[i]) else None;check(close(actual,row[name],2e-10),'linked '+name+' '+str(key))
 check(len(seen)==36,'incomplete linked registry')
 records=json.loads((ROOT/'review/tables/intervals.json').read_text());lookup={(v['contrast'],v['block_days']):v for v in records}
 check(len(records)==60 and len(lookup)==60 and set(lookup)=={(n,L) for n in NAMES for L in (7,3,14)},'interval registry')
 point=contrasts(sh)
 for L in (7,3,14):
  rng=np.random.default_rng(20261219);draw=[]
  for _ in range(50):
   parts=[];offset=0
   for n in YEARS:
    starts=rng.integers(0,n-L+1,size=(100,(n+L-1)//L))
    parts.append(offset+(starts[:,:,None]+np.arange(L)).reshape(100,-1)[:,:n]);offset+=n
   draw.append(contrasts(sharpe(x[np.concatenate(parts,axis=1)],1)))
  draw=np.concatenate(draw)
  for j,name in enumerate(NAMES):
   v=draw[:,j];finite=v[np.isfinite(v)];q=np.quantile(finite,[.025,.975],method='linear') if len(finite) else [None,None]
   row=lookup[(name,L)];estimate=float(point[j]) if np.isfinite(point[j]) else None
   check(close(estimate,row['estimate'],1e-10) and close(q[0],row['lower'],1e-10) and close(q[1],row['upper'],1e-10) and row['valid']==len(finite) and row['undefined']==5000-len(finite) and row['conditional_on_finite']==(len(finite)!=5000),'interval '+name+' '+str(L))
 # Matching rows are independently checked for count conservation, not source trades.
 match=json.loads((ROOT/'review/tables/matching_totals.json').read_text())
 check(isinstance(match,list) and len(match)>0,'matching registry')
 for row in match:
  c,o,l,r=(row[k] for k in ('common_same','opposite','left_only','right_only'))
  check(all(type(v) is int and v>=0 for v in (c,o,l,r,row['left_entries'],row['right_entries'])) and row['left_entries']==c+o+l and row['right_entries']==c+o+r,'matching count conservation')
 tex=ROOT/'review/thesis';check((tex/'standalone.tex').is_file(),'standalone thesis missing')
 for _ in range(2):
  p=subprocess.run(['pdflatex','-no-shell-escape','-interaction=nonstopmode','-halt-on-error','standalone.tex'],cwd=tex,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=180)
  check(p.returncode==0,'offline LaTeX rebuild failed '+p.stdout.decode(errors='replace')[-1000:])
 log=(tex/'standalone.log').read_text(errors='replace');check('Overfull \\hbox' not in log and 'undefined references' not in log,'LaTeX layout')
 import sys
 sys.path.insert(0,str(ROOT/'phase4b_runner/src'))
 from pdf_layout4b import check as check_pdf
 check(check_pdf(tex/'standalone.pdf')['status']=='pass','offline PDF layout')
 return {'status':'pass','network_isolated':True,'canonical_daily':int(x.size),'annual_accounts':108,'linked_accounts':len(seen),'contrasts':20,'intervals':len(records),'matching_rows':len(match),'latex_rebuilt':True,'limitations':'Source prices, labels, checkpoint fits, executions and account ledgers cannot be recreated from this archive.'}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
