"""Reporting over persisted daily and aggregate tables; never trains or selects."""
import argparse,hashlib,json,zipfile
from pathlib import Path
import numpy as np,pandas as pd
from evaluation import paired_block,sharpe

def produce(daily_path,metrics_path,output):
 out=Path(output);out.mkdir(parents=True,exist_ok=True);daily=pd.read_csv(daily_path);metrics=pd.read_csv(metrics_path)
 required={'fold','seed','arm','replay','date','daily_return'}
 if not required.issubset(daily):raise ValueError('daily schema missing '+str(required-set(daily)))
 if daily.duplicated(['fold','seed','arm','replay','date']).any():raise ValueError('duplicate daily key')
 metrics.to_csv(out/'metrics.csv',index=False);(out/'metrics.tex').write_text(metrics.to_latex(index=False,na_rep='--',escape=True))
 rows=[]
 for replay in ('calibrated','raw'):
  for comparator in (1,2,3,4,5,7):
   a=[];b=[];error=None
   for fold in sorted(daily.fold.unique()):
    x=daily[(daily.fold==fold)&(daily.replay==replay)&(daily.arm==6)].pivot(index='date',columns='seed',values='daily_return').sort_index()
    y=daily[(daily.fold==fold)&(daily.replay==replay)&(daily.arm==comparator)].pivot(index='date',columns='seed',values='daily_return').sort_index()
    if not x.index.equals(y.index) or not x.columns.equals(y.columns) or x.empty or x.isna().any().any() or y.isna().any().any():error='missing or unmatched dates/seeds';break
    dates=pd.to_datetime(x.index,utc=True)
    if len(dates)>1 and not (dates[1:]-dates[:-1]==pd.Timedelta(days=1)).all():error='noncontiguous calendar dates';break
    a.append(x.to_numpy());b.append(y.to_numpy())
   if error is None:
    try:r=paired_block(a,b)
    except ValueError as ex:error=str(ex)
   if error is not None:r={'estimate':None,'lower':None,'upper':None,'valid':0,'undefined':None,'draws':5000,'conditional':True}
   rows.append({'contrast':f'arm 6 minus arm {comparator}','replay':replay,**r,'unavailable_reason':error})

 result=pd.DataFrame(rows);result.to_csv(out/'paired_bootstrap.csv',index=False);(out/'paired_bootstrap.tex').write_text(result.to_latex(index=False,na_rep='--',escape=True))
 import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
 fig,ax=plt.subplots(figsize=(9,5));j=0
 for row in rows:
  if row['estimate'] is not None and row['lower'] is not None and row['upper'] is not None:
   ax.errorbar(row['estimate'],j,xerr=[[max(0,row['estimate']-row['lower'])],[max(0,row['upper']-row['estimate'])]],fmt='o',label=row['replay'] if j<2 else None)
  j+=1
 ax.axvline(0,color='black',lw=.8);ax.set_yticks(range(len(rows)),[r['replay']+' '+r['contrast'] for r in rows],fontsize=7);ax.set_xlabel('Paired annualized Sharpe difference');fig.tight_layout();fig.savefig(out/'paired_sharpe.pdf');fig.savefig(out/'paired_sharpe.png',dpi=180);plt.close(fig)
 return result

def training_curves(logfile,output):
 import re,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
 pattern=re.compile(r'TRAIN_EPOCH (\S+) seed (\d+) epoch (\d+) training_loss (\S+) validation_loss (\S+)')
 grouped={}
 for line in Path(logfile).read_text().splitlines():
  m=pattern.search(line)
  if m:grouped.setdefault((m[1],m[2]),[]).append((int(m[3]),float(m[4]),float(m[5])))
 if not grouped:return False
 n=len(grouped);fig,axes=plt.subplots(n,1,figsize=(8,max(3,2*n)),squeeze=False)
 for ax,((name,seed),vals) in zip(axes[:,0],grouped.items()):
  vals=sorted(set(vals));x,tr,va=zip(*vals);ax.plot(x,tr,label='training');ax.plot(x,va,label='validation');ax.set_title(Path(name).stem+' seed '+seed);ax.legend(fontsize=7)
 fig.tight_layout();fig.savefig(Path(output)/'training_curves.pdf');fig.savefig(Path(output)/'training_curves.png',dpi=150);plt.close(fig);return True

def package(root,paths,target):
 root=Path(root).resolve();target=Path(target);manifest=[]
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in paths:
   p=Path(p).resolve()
   if not p.is_file() or root not in p.parents:raise ValueError('outside workspace or missing: '+str(p))
   rel=str(p.relative_to(root));h=hashlib.sha256(p.read_bytes()).hexdigest();manifest.append({'path':rel,'bytes':p.stat().st_size,'sha256':h});z.write(p,rel)
  z.writestr('MANIFEST.json',json.dumps(manifest,indent=2))
 with zipfile.ZipFile(target) as z:
  bad=z.testzip()
  if bad:raise IOError('corrupt member '+bad)
  for m in manifest:
   if hashlib.sha256(z.read(m['path'])).hexdigest()!=m['sha256']:raise IOError('digest mismatch '+m['path'])
 return {'path':str(target.resolve()),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'bytes':target.stat().st_size,'members':len(manifest)}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('daily');p.add_argument('metrics');p.add_argument('output');a=p.parse_args();produce(a.daily,a.metrics,a.output)
