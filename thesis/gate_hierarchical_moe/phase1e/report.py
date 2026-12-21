"""Post-replay metrics and paired calendar-block evaluation."""
from pathlib import Path
import hashlib,json,zipfile,os,datetime as dt
import numpy as np,pandas as pd
from sklearn.metrics import average_precision_score,precision_score,recall_score,f1_score
P=Path(__file__).resolve().parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';ARMS=('P0','P1','P2','Q','QD');CONTRASTS=(('P2','Q'),('P2','P0'),('P1','P0'),('P2','P1'),('Q','P0'),('QD','Q'),('P2','QD'))
def sr(a,axis=-2):
 std=np.std(a,axis=axis,ddof=1)
 with np.errstate(divide='ignore',invalid='ignore'):return np.sqrt(365)*np.mean(a,axis=axis)/np.where(std>0,std,np.nan)
def loss(p,y):return -(y*np.log(np.clip(p,1e-12,1))+(1-y)*np.log(np.clip(1-p,1e-12,1)))
def main():
 out=P/'review';out.mkdir(exist_ok=True);summary=[];daily=[];groups=[];forecast=[];reliability=[];joint_signals=[];outcome=pd.read_csv(A/'data/phase0_corrected.csv',nrows=2368800);ot=outcome.decision_utc_ms.to_numpy('int64');spec=json.loads((A/'split_manifest.json').read_text());tracks={}
 for fold in (1,2,3):
  end=int(pd.Timestamp(spec['folds'][fold-1]['E'][1]).timestamp()*1000)
  for seed in (42,43,44):
   direction=np.load(P/f'data/fold{fold}_direction.npz');t=direction['timestamp'];ix=np.searchsorted(ot,t);assert np.array_equal(ot[ix],t);labels=outcome.outcome.to_numpy()[ix];obs=outcome.label_observed.to_numpy(bool)[ix];hit=np.isin(labels,[1,2]);strict=t+600200<end;cutoff=json.loads((A/f'runs/phase1/fold{fold}_seed{seed}/transforms.json').read_text())['training_hit_prevalence']
   for mode in ('raw','calibrated'):
    common_breakout=None
    for arm in ARMS:
     p=P/f'runs/fold{fold}_seed{seed}/{mode}_{arm}';r=json.loads((p/'COMPLETE.json').read_text());assert r['complete'];trace=np.load(p/'decision_trace.npz');assert np.array_equal(trace['timestamp'],t);B=trace['B'];D=trace['direction'];common_breakout=B if common_breakout is None else common_breakout;assert np.array_equal(B,common_breakout);assert np.isfinite(B).all() and np.isfinite(D).all();days=r['daily_returns'];v=np.array([x['return'] for x in days]);sh=float(sr(v[:,None])[0]) if len(v)>1 else None;summary.append({'fold':fold,'seed':seed,'mode':mode,'arm':arm,'gross_return':r['gross_compounded'],'sharpe':sh,'max_drawdown_fine':r['maximum_drawdown'],'turnover':r['turnover'],'trades':len(r['trades']),'min_equity':r['minimum_equity'],'max_equity':r['maximum_equity'],'end_equity':r['equity'],'cash_recovered_count':len(r['cash_recovered_days'])});tracks[(fold,seed,mode,arm)]=r
     for x in days:daily.append({'fold':fold,'seed':seed,'mode':mode,'arm':arm,**x})
     for x in r['group_stats']:groups.append({'fold':fold,'seed':seed,'mode':mode,'arm':arm,**{k:v for k,v in x.items() if k!='exits'},**{reason+'_'+k:val for reason,xx in x['exits'].items() for k,val in xx.items()}})
     for bounded in (False,True):
      use=obs&(strict if bounded else True);hs=use&hit;yhit=hit[use].astype(int);bd=B[use];label=labels[use];du=D[hs];uy=(labels[hs]==1).astype(int);nt=du!=.5;classi=np.where(label==1,0,np.where(label==2,1,2));p=np.column_stack((bd*D[use],bd*(1-D[use]),1-bd));yp=np.eye(3)[classi];pred=bd>=cutoff;ypred=du[nt]>.5
      row={'fold':fold,'seed':seed,'mode':mode,'arm':arm,'strict_bounded':bounded,'observed':int(use.sum()),'censored_total':int((~obs).sum()),'hits':int(hs.sum()),'breakout_prevalence':float(yhit.mean()),'breakout_log_loss':float(loss(bd,yhit).mean()),'breakout_brier':float(((bd-yhit)**2).mean()),'breakout_precision':float(precision_score(yhit,pred)) if pred.any() else None,'breakout_recall':float(recall_score(yhit,pred)) if yhit.any() else None,'breakout_f1':float(f1_score(yhit,pred)) if (yhit.any() or pred.any()) else None,'breakout_average_precision':float(average_precision_score(yhit,bd)) if yhit.any() else None,'direction_log_loss':float(loss(du,uy).mean()) if len(uy) else None,'direction_brier':float(((du-uy)**2).mean()) if len(uy) else None,'direction_accuracy_non_tie':float((ypred==uy[nt]).mean()) if nt.any() else None,'direction_precision_non_tie':float(precision_score(uy[nt],ypred)) if nt.any() and ypred.any() else None,'direction_recall_non_tie':float(recall_score(uy[nt],ypred)) if nt.any() and uy[nt].any() else None,'direction_f1_non_tie':float(f1_score(uy[nt],ypred)) if nt.any() and (uy[nt].any() or ypred.any()) else None,'direction_non_tie':int(nt.sum()),'direction_ties':int((~nt).sum()),'joint_log_loss':float(-np.log(np.clip(p[np.arange(len(p)),classi],1e-12,1)).mean()),'joint_brier':float(((p-yp)**2).sum(1).mean())};forecast.append(row)
      if not bounded:
       for typ,predv,truth in (('breakout',bd,yhit),('direction',du,uy)):
        bins=np.minimum((predv*10).astype(int),9)
        for k in range(10):
         q=bins==k;reliability.append({'fold':fold,'seed':seed,'mode':mode,'arm':arm,'kind':typ,'bin':k,'count':int(q.sum()),'mean_probability':float(predv[q].mean()) if q.any() else None,'observed_fraction':float(truth[q].mean()) if q.any() else None})
    p2=np.load(P/f'runs/fold{fold}_seed{seed}/{mode}_P2/decision_trace.npz');q=np.load(P/f'runs/fold{fold}_seed{seed}/{mode}_Q/decision_trace.npz');assert np.array_equal(p2['timestamp'],q['timestamp']);assert np.array_equal(p2['B'],q['B']);x=np.where((p2['B']>=cutoff)&(p2['direction']>=.55),1,np.where((p2['B']>=cutoff)&(p2['direction']<=.45),-1,0));y=np.where((q['B']>=cutoff)&(q['direction']>=.55),1,np.where((q['B']>=cutoff)&(q['direction']<=.45),-1,0));assert not np.any(x*y==-1);r2=tracks[(fold,seed,mode,'P2')];rq=tracks[(fold,seed,mode,'Q')];e2={z['entry_slot']:z['side'] for z in r2['trades']};eq={z['entry_slot']:z['side'] for z in rq['trades']};common=e2.keys()&eq.keys();joint_signals.append({'fold':fold,'seed':seed,'mode':mode,'eligible':len(x),'same_signal_nonzero':int(((x==y)&(x!=0)).sum()),'opposite_signals':int((x*y==-1).sum()),'P2_only_signal':int(((x!=0)&(y==0)).sum()),'Q_only_signal':int(((x==0)&(y!=0)).sum()),'both_abstain':int(((x==0)&(y==0)).sum()),'P2_entries':len(e2),'Q_entries':len(eq),'same_entry_time':len(common),'same_entry_side':sum(e2[z]==eq[z] for z in common)})
   print('REPORT_FOLD_SEED',fold,seed,flush=True)
 assert len(summary)==90;summary=pd.DataFrame(summary);days=pd.DataFrame(daily);group=pd.DataFrame(groups);summary.to_csv(out/'annual_metrics.csv',index=False);days.to_csv(out/'daily_returns.csv.gz',index=False,compression='gzip');days[days.day.isin([int(pd.Timestamp('2024-08-05',tz='UTC').timestamp()//86400),int(pd.Timestamp('2023-11-15',tz='UTC').timestamp()//86400)])].to_csv(out/'special_days.csv',index=False);group.to_csv(out/'entry_groups.csv',index=False);pd.DataFrame(forecast).to_csv(out/'forecast_metrics.csv',index=False);pd.DataFrame(reliability).to_csv(out/'reliability.csv',index=False);pd.DataFrame(joint_signals).to_csv(out/'signal_overlap.csv',index=False)
 linked=[]
 for mode in ('raw','calibrated'):
  for seed in (42,43,44):
   for arm in ARMS:
    paths=[tracks[(fold,seed,mode,arm)] for fold in (1,2,3)];scale=1.;peak=1.;maxdd=0.
    for x in paths:
     maxdd=max(maxdd,x['maximum_drawdown'],1-scale*x['minimum_equity']/peak);peak=max(peak,scale*x['maximum_equity']);scale*=x['equity']
    q=days[(days['seed']==seed)&(days['mode']==mode)&(days['arm']==arm)].sort_values('day');assert len(q)==1096 and np.all(np.diff(q.day)==1);values=q['return'].to_numpy();eq=np.r_[1.,np.cumprod(1+values)];dd=float(np.max(1-eq/np.maximum.accumulate(eq)));assert abs(eq[-1]-scale)<1e-7;linked.append({'seed':seed,'mode':mode,'arm':arm,'gross_return':scale-1,'sharpe':float(sr(values[:,None])[0]),'max_drawdown_fine':maxdd,'max_drawdown_daily':dd,'turnover':sum(x['turnover'] for x in paths)})
 linked=pd.DataFrame(linked);linked.to_csv(out/'linked_metrics.csv',index=False)
 annual_differences=[]
 for (fold,seed,mode),g in summary.groupby(['fold','seed','mode']):
  g=g.set_index('arm')
  for a,b in CONTRASTS:annual_differences.append({'fold':fold,'seed':seed,'mode':mode,'contrast':a+'-'+b,'sharpe_difference':g.loc[a,'sharpe']-g.loc[b,'sharpe'],'gross_return_difference':g.loc[a,'gross_return']-g.loc[b,'gross_return']})
 pd.DataFrame(annual_differences).to_csv(out/'annual_contrasts.csv',index=False);linked.groupby(['mode','arm'])[['gross_return','sharpe','max_drawdown_fine','max_drawdown_daily','turnover']].mean().reset_index().to_csv(out/'linked_seed_means.csv',index=False)
 contrasts=[]
 for mode in ('calibrated','raw'):
  folds=[];fold_dates=[]
  for fold in (1,2,3):
   arr=[];dayindex=None
   for arm in ARMS:
    q=days[(days['fold']==fold)&(days['mode']==mode)&(days['arm']==arm)].pivot(index='day',columns='seed',values='return').sort_index();assert list(q.columns)==[42,43,44] and q.notna().all().all();dayindex=q.index if dayindex is None else dayindex;assert q.index.equals(dayindex);arr.append(q.to_numpy())
   folds.append(np.stack(arr,axis=-1));fold_dates.append(dayindex.to_numpy())
  def differences(s):return np.stack([s[...,ARMS.index(a)]-s[...,ARMS.index(b)] for a,b in CONTRASTS],axis=-1)
  points=differences(sr(np.concatenate(folds,axis=0),axis=-3));assert np.allclose(points[:,0],points[:,6]+points[:,5]);mean=points.mean(0)
  for width in (3,7,14):
   rng=np.random.default_rng(20261219);draw=[]
   for j in range(50):
    res=[]
    for a in folds:
     n=len(a);starts=rng.integers(0,n-width+1,size=(100,(n+width-1)//width));ix=(starts[:,:,None]+np.arange(width)).reshape(100,-1)[:,:n];res.append(a[ix])
    s=sr(np.concatenate(res,axis=1),axis=-3);draw.append(differences(s).mean(axis=1))
   draw=np.concatenate(draw)
   for i,(a,b) in enumerate(CONTRASTS):
    z=draw[:,i];ok=np.isfinite(z);contrasts.append({'mode':mode,'contrast':a+'-'+b,'block_days':width,'estimate':float(mean[i]) if np.isfinite(mean[i]) else None,'lower':float(np.quantile(z[ok],.025)) if ok.any() else None,'upper':float(np.quantile(z[ok],.975)) if ok.any() else None,'valid_draws':int(ok.sum()),'undefined_draws':int((~ok).sum()),'seed42':points[0,i],'seed43':points[1,i],'seed44':points[2,i]})
  # One-day omission sensitivity, shared dates across paired seeds.
  x=np.concatenate(folds,axis=0);omissions=[]
  for j in range(len(x)):
   v=np.delete(x,j,axis=0);r=differences(sr(v,axis=-3)).mean(axis=0);omissions.append(r[0])
  pd.DataFrame({'utc_day':np.concatenate(fold_dates),'P2_minus_Q_without_day':omissions}).to_csv(out/f'leave_one_day_{mode}.csv',index=False)
  (out/f'leave_one_day_{mode}.json').write_text(json.dumps({'min':float(np.min(omissions)),'max':float(np.max(omissions)),'days':len(x)},indent=2))
 pd.DataFrame(contrasts).to_csv(out/'paired_contrasts.csv',index=False);print('REPORT_TABLES_COMPLETE',flush=True)
if __name__=='__main__':main()
