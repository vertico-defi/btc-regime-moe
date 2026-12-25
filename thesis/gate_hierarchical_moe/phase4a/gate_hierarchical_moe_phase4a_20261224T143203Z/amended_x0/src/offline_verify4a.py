"""Independent compact-review arithmetic; intended to run in a network namespace."""
import json,math,os,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
YEAR=(2023,2024,2025);SEEDS=(42,43,44);DAYS=(365,366,365)
CONDITIONS=('X0','X1','X2','X3');ARMS=('F','A','N');SCREENS=('native','p20')

def can(c,a,s):return ('X1' if c=='X2' and a=='F' else c,a,s)
KEYS=tuple(dict.fromkeys(can(c,a,s) for c in CONDITIONS for a in ARMS for s in SCREENS));INDEX={k:i for i,k in enumerate(KEYS)}
def sr(x,axis):
 mean=np.mean(x,axis=axis);std=np.std(x,axis=axis,ddof=1)
 with np.errstate(divide='ignore',invalid='ignore'):value=np.sqrt(365)*mean/std
 return np.where((std>0)&(np.ptp(x,axis=axis)>0)&np.isfinite(value),value,np.nan)
def terms(*args):
 out={}
 for sign,key in args:
  k=can(*key);out[k]=out.get(k,0)+sign
 return {k:v for k,v in out.items() if v}
def registry(screen):
 out={};key=lambda c,a:(c,a,screen)
 def D(c):return [(1,key(c,'N')),(-1,key(c,'A'))]
 for c in CONDITIONS:
  out['D_'+c]=terms(*D(c));out['NminusF_'+c]=terms((1,key(c,'N')),(-1,key(c,'F')))
 for low,high in [('X0','X1'),('X1','X2'),('X2','X3')]:
  for arm in ARMS:
   if (low,high,arm)==('X1','X2','F'):continue
   out[f'{arm}_{high}_minus_{low}']=terms((1,key(high,arm)),(-1,key(low,arm)))
  out[f'D_{high}_minus_{low}']=terms(*D(high),*((-v,k) for v,k in D(low)))
 for arm in ('N','A'):out[f'{arm}_X3_minus_X1']=terms((1,key('X3',arm)),(-1,key('X1',arm)))
 out['D_X3_minus_X1']=terms(*D('X3'),*((-v,k) for v,k in D('X1')))
 if len(out)!=22:raise ValueError('independent contrast count')
 return out

def contrast(s,terms):
 vals=[sign*s[...,INDEX[k]] for k,sign in terms.items()]
 return np.mean(np.sum(np.stack(vals),axis=0),axis=-1)
def equal(a,b,tol=2e-10):
 if a is None:return not np.isfinite(b)
 return bool(np.isfinite(b) and abs(float(a)-float(b))<=tol)

def run():
 parent=os.environ.get('PHASE4A_PARENT_NETNS')
 if not parent or os.readlink('/proc/self/ns/net')==parent:raise RuntimeError('network namespace isolation not established')
 with np.load(ROOT/'numeric/canonical.npz',allow_pickle=False) as z:
  r=z['daily'];ext=z['extrema'];keys=z['keys'];dates=z['dates'];valid=z['valid']
 if r.shape!=(1096,3,22) or ext.shape!=(3,3,22,5) or valid.shape!=r.shape or valid.dtype!=bool or not valid.all() or keys.tolist()!=['|'.join(k) for k in KEYS]:raise ValueError('numeric matrix or alias keys')
 expected=(np.datetime64('2023-01-01')+np.arange(1096)).astype('datetime64[D]').astype(str)
 if not np.array_equal(dates,expected) or not np.isfinite(r).all() or not np.isfinite(ext).all() or np.any(r<=-1):raise ValueError('invalid daily calendar or economics')
 annual=json.loads((ROOT/'review/tables/annual.json').read_text());linked=json.loads((ROOT/'review/tables/linked.json').read_text());intervals=json.loads((ROOT/'review/tables/intervals.json').read_text());sensitivity=json.loads((ROOT/'review/tables/sensitivity.json').read_text());slice_2425=json.loads((ROOT/'review/tables/slice_2024_2025.json').read_text())
 amap={(q['year'],q['seed'],q['condition'],q['arm'],q['screen']):q for q in annual};lmap={(q['seed'],q['condition'],q['arm'],q['screen']):q for q in linked}
 if len(amap)!=216 or len(lmap)!=72 or len(intervals)!=132 or len(sensitivity)!=44 or len(slice_2425)!=72:raise ValueError('table key counts')
 pos=0
 for yi,(year,n) in enumerate(zip(YEAR,DAYS)):
  x=r[pos:pos+n]; pos+=n;growth=np.prod(1+x,axis=0)-1;sh=sr(x,0)
  for si,seed in enumerate(SEEDS):
   for c in CONDITIONS:
    for a in ARMS:
     for screen in SCREENS:
      j=INDEX[can(c,a,screen)];row=amap[(year,seed,c,a,screen)];e=ext[yi,si,j]
      if not equal(row['gross_return'],growth[si,j]) or not equal(row['sharpe'],sh[si,j]) or not equal(row['max_drawdown'],e[3]) or not equal(row['turnover'],e[4]) or abs(np.prod(1+x[:,si,j])-e[2])>2e-10:raise ValueError('annual reconstruction mismatch')
 growth=np.prod(1+r,axis=0)-1;sh=sr(r,0);scale=np.ones((3,22));peak=np.ones((3,22));dd=np.zeros((3,22));turn=np.zeros((3,22))
 for year in range(3):
  low,high,end,worst,turnover=np.moveaxis(ext[year],-1,0);dd=np.maximum(dd,np.maximum(worst,1-scale*low/peak));peak=np.maximum(peak,scale*high);scale*=end;turn+=turnover
 for si,seed in enumerate(SEEDS):
  for c in CONDITIONS:
   for a in ARMS:
    for screen in SCREENS:
     j=INDEX[can(c,a,screen)];row=lmap[(seed,c,a,screen)]
     for key,value in [('gross_return',growth[si,j]),('sharpe',sh[si,j]),('max_drawdown',dd[si,j]),('turnover',turn[si,j])]:
      if not equal(row[key],value):raise ValueError('linked reconstruction mismatch')
 slice_map={(q['seed'],q['condition'],q['arm'],q['screen']):q for q in slice_2425}
 if len(slice_map)!=72:raise ValueError('descriptive slice key count')
 xx=r[365:];slice_growth=np.prod(1+xx,axis=0)-1;slice_sh=sr(xx,0);scale=np.ones((3,22));peak=np.ones((3,22));slice_dd=np.zeros((3,22));slice_turn=np.zeros((3,22))
 for year in (1,2):
  low,high,end,worst,turnover=np.moveaxis(ext[year],-1,0);slice_dd=np.maximum(slice_dd,np.maximum(worst,1-scale*low/peak));peak=np.maximum(peak,scale*high);scale*=end;slice_turn+=turnover
 for si,seed in enumerate(SEEDS):
  for c in CONDITIONS:
   for a in ARMS:
    for screen in SCREENS:
     j=INDEX[can(c,a,screen)];row=slice_map[(seed,c,a,screen)]
     for key,value in [('gross_return',slice_growth[si,j]),('sharpe',slice_sh[si,j]),('max_drawdown',slice_dd[si,j]),('turnover',slice_turn[si,j])]:
      if not equal(row[key],value):raise ValueError('2024–2025 descriptive slice mismatch')
 look={(x['screen'],x['contrast'],x['block_days']):x for x in intervals};regs={(screen,k):v for screen in SCREENS for k,v in registry(screen).items()};point=sr(r,0);offsets=(0,365,731)
 sens={(x['screen'],x['contrast']):x for x in sensitivity};slices=((0,365),(365,731),(731,1096))
 if set(sens)!=set(regs):raise ValueError('sensitivity registry mismatch')
 annual_sh=[sr(r[a:b],0) for a,b in slices];omit_sh=[sr(np.concatenate([r[a:b] for j,(a,b) in enumerate(slices) if j!=i]),0) for i in range(3)]
 for key,terms in regs.items():
  row=sens[key];seed=np.sum(np.stack([sign*point[:,INDEX[k]] for k,sign in terms.items()]),axis=0)
  for i,sid in enumerate(SEEDS):
   if not equal(row[f'seed_{sid}'],seed[i]):raise ValueError('seed contrast mismatch')
  if not equal(row['linked'],np.mean(seed)):raise ValueError('linked sensitivity mismatch')
  for i,year in enumerate(YEAR):
   if not equal(row[f'year_{year}'],contrast(annual_sh[i],terms)) or not equal(row[f'omit_{year}'],contrast(omit_sh[i],terms)):raise ValueError('annual sensitivity mismatch')
 for width in (7,3,14):
  rng=np.random.default_rng(20261219);draws={k:[] for k in regs}
  for _ in range(50):
   idx=[]
   for off,n in zip(offsets,DAYS):
    start=rng.integers(0,n-width+1,size=(100,math.ceil(n/width)));idx.append(off+(start[...,None]+np.arange(width)).reshape(100,-1)[:,:n])
   sampled=sr(r[np.concatenate(idx,axis=1)],1)
   for k,v in regs.items():draws[k].append(contrast(sampled,v))
  for k,v in regs.items():
   row=look[(k[0],k[1],width)];samples=np.concatenate(draws[k]);good=samples[np.isfinite(samples)];bounds=np.quantile(good,[.025,.975],method='linear') if len(good) else [np.nan,np.nan]
   if row['valid']!=len(good) or row['undefined']!=5000-len(good) or not equal(row['estimate'],contrast(point,v)) or not equal(row['lower'],bounds[0]) or not equal(row['upper'],bounds[1]):raise ValueError('bootstrap reconstruction mismatch')
 # Re-render figures from included aggregate inputs, without workspace files.
 sys.path.insert(0,str(ROOT/'phase4a_runner/src'));import report4a
 diags=[json.loads((ROOT/f'review/diagnostics/fold{fold}_seed{seed}.json').read_text()) for fold in (1,2,3) for seed in SEEDS]
 report4a._figures(intervals,diags,report4a._summary(linked));report4a._more_figures(diags,report4a._summary(annual,years=True),r)
 for _ in range(2):
  proc=subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','standalone.tex'],cwd=ROOT/'review',capture_output=True,timeout=180)
  if proc.returncode:raise ValueError('offline LaTeX failed')
 print(json.dumps({'status':'pass','annual_logical':216,'linked_logical':72,'canonical_daily':int(r.size),'contrasts':44,'intervals':132,'figures_rebuilt':True,'latex_rebuilt':True,'network_isolated':True}),flush=True)
if __name__=='__main__':run()
