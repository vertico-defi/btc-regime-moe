"""Evaluate committed Phase 2 accounts; labels never enter execution."""
import json,math
from collections import defaultdict
from pathlib import Path
import numpy as np,pandas as pd
from scipy.special import expit,logit
import engine,paired_phase2
from decision_stream import ARMS
from evaluation_labels import labels_for_purged
from forecast_scoring import score
from match_phase2 import match
from phase2_reader import read_phase2
from phase2_run_paths import config,identity,resolver,year_grid,same,status
from phase2_stream_loader import load_stream
P=Path(__file__).resolve().parent.parent

def _rows(records,out,name):
 if not records:pd.DataFrame().to_csv(out/name,index=False);return
 pd.DataFrame(records).to_csv(out/name,index=False,float_format='%.17g')
def _mean(frame,keys):
 numeric=[c for c in frame.select_dtypes(include=[np.number]).columns if c not in keys]
 return frame.groupby(keys,as_index=False,sort=True)[numeric].agg(lambda v:float(np.mean(v.to_numpy(dtype=float))))
def _entry_counts(base,r,tr,cutoff):
 b=tr['B'];p=tr['direction'];g=tr['group'];scheduled=tr['scheduled'];flat=tr['flat_opportunity'];order=tr['order'];bp=b>=cutoff;dp=(p>=.55)|(p<=.45);out=[]
 for group in (-1,0,1,2,3,4):
  q=np.ones(len(g),dtype=bool) if group==-1 else g==group;post=q&scheduled;idx=[x for x in r['trades'] if group==-1 or int(g[np.searchsorted(tr['timestamp']//100,int(x['entry_slot'])-1)])==group];cancellations=sum(1 for ev in r['events'] if ev[1]=='cancel_entry' and (group==-1 or int(g[np.searchsorted(tr['timestamp']//100,int(ev[0])-1)])==group));row=dict(**base,group=group,scheduled_minutes=(r['end']-r['start'])//60000 if group==-1 else None,eligible=int(q.sum()),calendar_permitted=int(post.sum()),breakout_pass=int((q&bp).sum()),breakout_pass_post=int((post&bp).sum()),direction_pass=int((q&dp).sum()),direction_pass_post=int((post&dp).sum()),joint_pass=int((q&bp&dp).sum()),joint_pass_post=int((post&bp&dp).sum()),flat_opportunities=int((post&flat).sum()),orders=int((q&order).sum()),cancellations=cancellations,fills=len(idx),exposure_decisions=int((q&(tr['position']!=0)).sum()),held_seconds=sum(int(x['exit_slot'])-int(x['entry_slot']) for x in idx)/10.)
  assert row['orders']==row['fills']+row['cancellations']
  for reason in ('hit','timeout','gap'):
   part=[x for x in idx if x['reason']==reason];row[reason+'_count']=len(part);row[reason+'_log_growth']=math.fsum(math.log1p(x['return']) for x in part);row[reason+'_mean_log_bp']=(1e4*row[reason+'_log_growth']/len(part) if part else None)
  out.append(row)
 return out

def evaluate():
 cfg,fp=config();done=json.loads((P/'review/production_complete.json').read_text());assert done['status']=='pass' and done['config_sha256']==fp and done['accounts']==81;exact=resolver();out=P/'review';annual=[];daily=[];entries=[];scores=[];reliability=[];matching=[];matches=[];examples=[];support=[];probes=[];completed=0
 for fold in (1,2,3):
  first=load_stream(fold,42,'T');lo=first['lo'];hi=first['guard_end'];grid=year_grid(lo,hi);keep,obs,y=labels_for_purged(first['timestamp'],lo,hi);assert len(obs)==int(keep.sum());full_obs=np.zeros(len(keep),dtype=bool);full_obs[keep]=obs;full_y=np.full(len(keep),-1,dtype=np.int8);full_y[keep]=y
  # Fixed forecast-only references share the exact same active-hit scoring sample.
  with np.load(P/'data/development_features.npz',allow_pickle=False) as ff:
   ft=ff['timestamp'];ix=np.searchsorted(ft,first['timestamp']);assert np.all(ix<len(ft)) and np.array_equal(ft[ix],first['timestamp']);active=ff['I'][ix];zz=ff['Z'][ix];jj=ff['J'][ix]
  heads=json.loads((P/f'heads/fold{fold}.json').read_text());mref=load_stream(fold,42,'M')['direction'];refs={'M':mref,'old_negative_Z':expit(heads['gains']['old_negative_Z_probe']['gain']*(-zz)),'active_J':expit(heads['gains']['active_J_probe']['gain']*(active*jj))}
  for name,prob in refs.items():
   sr,_=score(first['B'],prob,full_y,full_obs,keep&active);probes.append({'fold':fold,'year':2022+fold,'probe':name,**sr})
  for seed in (42,43,44):
   source=P/f'data/fold{fold}_seed{seed}_streams.npz'
   with np.load(source,allow_pickle=False) as z:pt=z['p_T'];pm=z['p_M'];I=z['I'];D=z['D'];w=z['N_weight'];pn=z['p_N'];t=z['timestamp'];assert np.array_equal(t,first['timestamp']);same_neutral=w*pt+(1-w)*.5;assert np.allclose(pn-same_neutral,(1-w)*(pm-.5),atol=2e-16,rtol=0);assert np.allclose(pn,same_neutral,atol=2e-16,rtol=0);assert np.all(pm==.5) and np.all((pn-.5)*(pt-.5)>=0)
   accounts={};traces={}
   for arm in ARMS:
    key=(fold,seed,arm);stream=load_stream(*key);fingerprint=identity(fp,key,stream,False);r,tr,_=read_phase2(P/f'runs/fold{fold}_seed{seed}/{arm}',key,fingerprint,pilot=False,lo=lo,hi=hi,guard_end=hi,t=stream['timestamp'],b=stream['B'],p=stream['direction'],groups=stream['group'],grid=grid,cutoff=stream['cutoff'],decimal_direction=exact);base={'fold':fold,'year':2022+fold,'seed':seed,'arm':arm};metric=engine.measure(r,'phase2');annual.append(metric)
    expected_days=366 if fold==2 else 365;assert len(r['daily_returns'])==expected_days
    for row in r['daily_returns']:daily.append(dict(fold=fold,seed=seed,arm=arm,cell='phase2',**row))
    entries.extend(_entry_counts(base,r,tr,stream['cutoff']))
    cal=json.loads((P/f'calibration/fold{fold}_seed{seed}_{arm}.json').read_text())['calibration'];x=logit(np.clip(stream['direction'],1e-12,1-1e-12));calp=np.where(stream['direction']==.5,.5,expit(float(cal['slope'])*x));bp=stream['B']>=stream['cutoff']
    for mode,prob in (('raw',stream['direction']),('C_calibrated_score_only',calp)):
     for sub,subset in (('all',keep),('B_pass',keep&bp)):
      result,bins=score(stream['B'],prob,full_y,full_obs,subset,cutoff=stream['cutoff']);scores.append(dict(**base,mode=mode,subset=sub,**result));reliability.extend(dict(**base,mode=mode,subset=sub,**v) for v in bins)
    if arm in ('A','A0','N','N0'):accounts[arm]=r;traces[arm]=tr
    if arm=='N':
     slots=tr['timestamp']//100;entries_idx=np.searchsorted(slots,np.array([x['entry_slot']-1 for x in r['trades']],dtype=np.int64));assert np.all(entries_idx<len(slots));sides=np.array([x['side'] for x in r['trades']],dtype=np.int8);nonneutral=pt[entries_idx]!=.5;opposite=int((nonneutral&(sides*(pt[entries_idx]-.5)<0)).sum());assert opposite==0;ties=int((~nonneutral).sum());direction=(pn>=.55)|(pn<=.45);samecall=(same_neutral>=.55)|(same_neutral<=.45);categories={'all':np.ones(len(t),bool),'B_pass':bp,'calendar_permitted':tr['scheduled'],'assuming_flat':tr['scheduled']&bp&direction,'available':tr['scheduled']&tr['flat_opportunity'],'submitted':tr['order']};filled=np.zeros(len(t),bool);filled[entries_idx]=True;categories['filled']=filled
     canceled=np.zeros(len(t),bool);cancel_slots=np.array([v[0]-1 for v in r['events'] if v[1]=='cancel_entry'],dtype=np.int64);cancel_idx=np.searchsorted(slots,cancel_slots);assert np.all(cancel_idx<len(slots)) and np.array_equal(slots[cancel_idx],cancel_slots);canceled[cancel_idx]=True;categories['cancelled']=canceled
     for subset,q in categories.items():
      disagreement=q&(tr['group']==1);ww=w[q];delta=np.abs(pn-.5)-np.abs(pt-.5);opposing=((pt>=.55)&(pm<=.45))|((pt<=.45)&(pm>=.55));sidechange=(pt!=.5)&(np.sign(pn-.5)!=np.sign(pt-.5));confchange=np.abs(pn-.5)!=np.abs(pt-.5);active_days=len(np.unique(t[q&I]//86400000));summary=dict(fold=fold,year=2022+fold,seed=seed,subset=subset,origins=int(q.sum()),active=int((q&I).sum()),active_days=active_days,inactive=int((q&~I).sum()),D=int((q&D).sum()),active_disagreement=int(disagreement.sum()),active_agreement=int((q&(tr['group']==2)).sum()),active_tie=int((q&(tr['group']==3)).sum()),opposing_threshold_calls=int((q&opposing).sum()),trend_ties=int((q&(pt==.5)).sum()),nonneutral_M=int((q&(pm!=.5)).sum()),side_changed_vs_trend=int((q&sidechange).sum()),confidence_changed_vs_trend=int((q&confchange).sum()),mean_confidence_change=float(np.mean(delta[q])) if q.any() else None,threshold_changed_vs_same_weights_neutral=int((q&(direction!=samecall)).sum()),opposite_trend_fills=opposite if subset=='filled' else None,trend_tie_fills=ties if subset=='filled' else None,mean_N_weight=float(np.mean(ww)) if len(ww) else None)
      for label,percentile in (('q05',.05),('q25',.25),('median',.5),('q75',.75),('q95',.95)):
       summary['N_weight_'+label]=float(np.quantile(ww,percentile)) if len(ww) else None
       for groupname,mask in (('inactive',q&~I),('disagreement',disagreement),('agreement',q&(tr['group']==2)),('tie',q&(tr['group']==3))):summary['N_weight_'+groupname+'_'+label]=float(np.quantile(w[mask],percentile)) if mask.any() else None
      support.append(summary)
    completed+=1;status('evaluation_accounts',completed=completed,expected=81,key=list(key))
   for left,right in (('N','A'),('N','N0')):
    summary,rows,example=match(left,right,accounts[left],accounts[right],traces[left],traces[right],first['cutoff']);matches.append(dict(fold=fold,year=2022+fold,seed=seed,**summary));matching.extend(dict(fold=fold,year=2022+fold,seed=seed,**x) for x in rows)
    if example is not None:examples.append(dict(fold=fold,year=2022+fold,seed=seed,**example))
   for a,b in (('N','N0'),('A','A0')):same((accounts[a],traces[a]),(accounts[b],traces[b]))
  del grid
 annual=pd.DataFrame(annual);daily=pd.DataFrame(daily);assert len(annual)==81 and len(daily)==29592;linked=engine.linked(annual,daily);assert len(linked)==27
 # Every per-arm annual and linked summary is computed before averaging seeds.
 annual.to_csv(out/'annual_metrics.csv',index=False,float_format='%.17g');linked.to_csv(out/'linked_metrics.csv',index=False,float_format='%.17g');_mean(annual,['fold','arm']).to_csv(out/'annual_means.csv',index=False,float_format='%.17g');_mean(linked,['arm']).to_csv(out/'linked_means.csv',index=False,float_format='%.17g');daily.to_csv(out/'daily_returns.csv.gz',index=False,float_format='%.17g',compression='gzip')
 _rows(entries,out,'entry_groups.csv');_rows(scores,out,'forecast_scores.csv');_rows(reliability,out,'reliability.csv');_rows(matches,out,'match_summary.csv');_rows(matching,out,'trade_matching.csv');_rows(examples,out,'first_divergence.csv');_rows(support,out,'gate_support.csv');_rows(probes,out,'forecast_probes.csv')
 paired=paired_phase2.compute(daily,out)
 # Identical account paths imply algebraic equalities wherever constituents exist.
 for width in (7,3,14):
  q=paired.loc[paired.block_days==width].set_index('contrast')
  for c in ('N-N0','A-A0','interaction'):
   vals=q.loc[c,['estimate','lower','upper']].to_numpy(dtype=float);assert np.all(vals[np.isfinite(vals)]==0),c
  x=q.loc['N-A',['estimate','lower','upper']].to_numpy(dtype=float);y=q.loc['N0-A0',['estimate','lower','upper']].to_numpy(dtype=float);assert np.array_equal(x,y,equal_nan=True)
 (out/'evaluation_checks.json').write_text(json.dumps({'status':'pass','annual_accounts':len(annual),'linked_accounts':len(linked),'daily_rows':len(daily),'N_equals_N0_and_A_equals_A0':'economic and trace exact per account','M_sharpe':'undefined when constant','no_opposite_N_fills':True,'config_sha256':fp},indent=2)+'\n');status('evaluation_complete',annual=len(annual),linked=len(linked),daily_rows=len(daily))
