"""Verify and evaluate every committed Phase 3A account; score only after trading."""
import json, math, os
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import expit,logit
import engine,paired
from routing import ARMS
from clock import make_parts
from preflight import A,B,sha
from evaluation_labels import labels_for_purged
from forecast_scoring import score
from match_phase3a import match
from phase3a_reader import read_phase3a
from phase3a_run_paths import resolver,year_grid,load_stream,identity
from diagnostics_phase3a import diversity,routing,influence
P=Path(__file__).resolve().parent.parent

def _rows(data,out,name):
 pd.DataFrame(data).to_csv(out/name,index=False,float_format='%.17g')

def _mean(frame,keys):
 numeric=[c for c in frame.select_dtypes(include=[np.number]).columns if c not in keys and c!='seed']
 return frame.groupby(keys,as_index=False,sort=True)[numeric].agg(lambda v:float(np.mean(v.to_numpy(dtype=float))))

def _entry_counts(base,r,tr,cutoff):
 b=tr['B'];p=tr['direction'];g=tr['group'];scheduled=tr['scheduled'];flat=tr['flat_opportunity'];order=tr['order'];bp=b>=cutoff;dp=(p>=.55)|(p<=.45);out=[]
 for group in (-1,0,1,2,3,4):
  q=np.ones(len(g),dtype=bool) if group==-1 else g==group;post=q&scheduled
  def matches(slot):
   j=np.searchsorted(tr['timestamp']//100,int(slot)-1)
   if j>=len(g) or tr['timestamp'][j]//100!=int(slot)-1:raise ValueError('trade not on decision clock')
   return group==-1 or g[j]==group
  idx=[x for x in r['trades'] if matches(x['entry_slot'])];cancellations=sum(1 for ev in r['events'] if ev[1]=='cancel_entry' and matches(ev[0]))
  row=dict(base,group=group,scheduled_minutes=(r['end']-r['start'])//60000 if group==-1 else None,eligible=int(q.sum()),calendar_permitted=int(post.sum()),breakout_pass=int((q&bp).sum()),breakout_pass_post=int((post&bp).sum()),direction_pass=int((q&dp).sum()),direction_pass_post=int((post&dp).sum()),joint_pass=int((q&bp&dp).sum()),joint_pass_post=int((post&bp&dp).sum()),flat_opportunities=int((post&flat).sum()),orders=int((q&order).sum()),cancellations=cancellations,fills=len(idx),exposure_decisions=int((q&(tr['position']!=0)).sum()),held_seconds=sum(int(x['exit_slot'])-int(x['entry_slot']) for x in idx)/10.)
  if row['orders']!=row['fills']+row['cancellations']:raise ValueError('entry funnel does not reconcile')
  for reason in ('hit','timeout','gap'):
   part=[x for x in idx if x['reason']==reason];row[reason+'_count']=len(part);row[reason+'_log_growth']=math.fsum(math.log1p(x['return']) for x in part);row[reason+'_mean_log_bp']=(1e4*row[reason+'_log_growth']/len(part) if part else None)
  row['gap_zeroed_log_growth']=row['hit_log_growth']+row['timeout_log_growth'];out.append(row)
 return out

def _u_check(fold,seed,r,tr):
 old=B/f'runs/fold{fold}_seed{seed}/U'; marker=engine.get(old/'COMMIT.json');p=old/'COMPLETE.json'
 if engine.sha(p)!=marker['account_sha256']:raise ValueError('Phase 2 U account hash mismatch')
 ref=engine.get(p)
 if engine.sha(old/'decision_trace.npz')!=ref['trace_sha256']:raise ValueError('Phase 2 U trace hash mismatch')
 oldtr=engine.load(old/'decision_trace.npz')
 for key in ('trades','events','daily_returns','turnover','equity','minimum_equity','maximum_equity','cash_recovered_days'):
  if engine.clean(r[key])!=engine.clean(ref[key]):raise ValueError(f'U historical economics mismatch: {fold} {seed} {key}')
 for key in ('timestamp','B','direction','position','pending','equity','scheduled','flat_opportunity','order'):
  if not np.array_equal(tr[key],oldtr[key]):raise ValueError(f'U historical trace mismatch: {fold} {seed} {key}')
 return {'fold':fold,'seed':seed,'status':'pass','economic_and_decision_trace_equal':True}

def evaluate():
 cfg=P/'CONFIG_FROZEN.json';cfg_hash=sha(cfg);production=json.loads((P/'review/production_complete.json').read_text())
 if production.get('status')!='pass' or production.get('config_sha256')!=cfg_hash or production.get('accounts')!=90:raise ValueError('90 verified production accounts required')
 out=P/'review';out.mkdir(exist_ok=True);exact=resolver();annual=[];daily=[];entries=[];scores=[];reliability=[];matching=[];matches=[];examples=[];div=[];routers=[];effects=[];u_checks=[];contexts=[]
 split=json.loads((A/'split_manifest.json').read_text())
 with np.load(B/'data/development_features.npz',allow_pickle=False) as z:feature_t=z['timestamp'];feature_vol=z['log_v']
 for fold in (1,2,3):
  parts=make_parts(split['folds'][fold-1]);fitlo,fithi=parts['A_fit'];fitvol=feature_vol[(feature_t>=fitlo)&(feature_t<fithi)];edges=np.quantile(fitvol,[1/3,2/3]);first=load_stream(fold,42,'E1');lo=first['lo'];hi=first['guard_end'];grid=year_grid(lo,hi);keep,obs,y=labels_for_purged(first['timestamp'],lo,hi);full_obs=np.zeros(len(keep),dtype=bool);full_obs[keep]=obs;full_y=np.full(len(keep),-1,dtype=np.int8);full_y[keep]=y
  for seed in (42,43,44):
   base={'fold':fold,'year':2022+fold,'seed':seed};source=P/f'data/fold{fold}_seed{seed}_E.npz';marker=json.loads(source.with_name(source.stem+'_COMMIT.json').read_text())
   if sha(source)!=marker['sha256']:raise ValueError('E stream hash mismatch')
   with np.load(source,allow_pickle=False) as z:data={k:z[k] for k in z.files}
   t=data['timestamp'];Pbank=data['P'];bp=data['B']>=first['cutoff'];scheduled=t+600200<hi;masks={'all':np.ones(len(t),bool),'calendar_permitted':scheduled,'breakout_pass':bp}
   div.extend(diversity(Pbank,masks,base));routers.extend(routing(Pbank,{a:data['weight_'+a] for a in ('K','A','N')},masks,base));effects.extend(influence({a:data['p_'+a] for a in ('N','A','K','F')},masks,base))
   # B-validation is selected solely by time and independent of outcome labels.
   with np.load(P/f'data/fold{fold}_seed{seed}_routed.npz',allow_pickle=False) as z:
    bt=z['timestamp'];a,b=parts['B_validation'];q=(bt>=a)&(bt<b);bank=z['P'][q];ba,bb=parts['B_fit'];fitq=(bt>=ba)&(bt<bb);fixed_mean=z['weight_N'][fitq].mean(axis=0);fixed_prediction=Pbank@fixed_mean;effects.extend(influence({'N':data['p_N'],'A':fixed_prediction,'K':fixed_prediction,'F':fixed_prediction},{'forecast_only_fixed_B_fit_mean':np.ones(len(t),bool)},base)[:1])
    div.extend(diversity(bank,{'B_validation':np.ones(len(bank),bool)},base));routers.extend(routing(bank,{'K':z['weight_K'],'A':z['weight_A'][q],'N':z['weight_N'][q]},{'B_validation':np.ones(len(bank),bool)},base))
   accounts={};traces={}
   for arm in ARMS:
    key=(fold,seed,arm);stream=load_stream(*key);fp=identity(cfg_hash,key,stream,False)
    r,tr,_=read_phase3a(P/f'runs/fold{fold}_seed{seed}/{arm}',key,fp,pilot=False,lo=lo,hi=hi,guard_end=hi,t=stream['timestamp'],b=stream['B'],p=stream['direction'],groups=stream['group'],grid=grid,cutoff=stream['cutoff'],decimal_direction=exact)
    metric=engine.measure(r,'phase3a');annual.append(metric)
    for row in r['daily_returns']:daily.append(dict(fold=fold,seed=seed,arm=arm,cell='phase3a',**row))
    if len(r['daily_returns'])!=(366 if fold==2 else 365):raise ValueError('incorrect day count')
    entries.extend(_entry_counts(dict(base,arm=arm),r,tr,stream['cutoff']))
    cal=json.loads((P/f'calibration/fold{fold}_seed{seed}_{arm}.json').read_text())['calibration'];x=logit(np.clip(stream['direction'],1e-12,1-1e-12));calp=np.where(stream['direction']==.5,.5,expit(float(cal['slope'])*x))
    for mode,prob in (('raw',stream['direction']),('C_calibrated_score_only',calp)):
     for sub,subset in (('all',keep),('B_pass',keep&bp),('B_fail',keep&~bp)):
      result,bins=score(stream['B'],prob,full_y,full_obs,subset,cutoff=stream['cutoff']);scores.append(dict(base,arm=arm,mode=mode,subset=sub,**result));reliability.extend(dict(base,arm=arm,mode=mode,subset=sub,**v) for v in bins)
    if arm in ('N','A','F','S','U'):accounts[arm]=r;traces[arm]=tr
    if arm=='U':u_checks.append(_u_check(fold,seed,r,tr))
   for right in ('A','F','S','U'):
    summary,rows,example=match('N',right,accounts['N'],accounts[right],traces['N'],traces[right],first['cutoff']);matches.append(dict(base,**summary));matching.extend(dict(base,**x) for x in rows)
    if example is not None:examples.append(dict(base,**example))
   # Directional hit loss and weights in each observed context, with explicit support.
   feature_ix=np.searchsorted(feature_t,t)
   if np.any(feature_ix>=len(feature_t)) or not np.array_equal(feature_t[feature_ix],t):raise ValueError('context feature join mismatch')
   bands=np.searchsorted(edges,feature_vol[feature_ix],side='right')
   for name,values,levels in [('I',data['h'][:,3],(0,1)),('D',data['h'][:,4],(0,1)),('volatility_tertile',bands,(0,1,2))]:
    for level in levels:
     member=values==level;q=keep&full_obs&np.isin(full_y,[1,2])&member;target=(full_y[q]==1);num=int(q.sum())
     row=dict(base,context=name,level=level,origins=int(member.sum()),hit_support=num,vol_edge_1=float(edges[0]),vol_edge_2=float(edges[1]),side_disagreement=int(((Pbank[member].min(axis=1)<.5)&(Pbank[member].max(axis=1)>.5)).sum()))
     for j in range(4):
      v=Pbank[q,j];row[f'E{j+1}_log_loss']=float(-np.log(np.clip(np.where(target,v,1-v),1e-12,1)).mean()) if num else None
      for arm in ('A','N'):row[f'{arm}_mean_weight_E{j+1}']=float(data['weight_'+arm][q,j].mean()) if num else None
     if num:
      uniform=Pbank[q].mean(axis=1);uniform_loss=-np.log(np.clip(np.where(target,uniform,1-uniform),1e-12,1));row['uniform_log_loss']=float(uniform_loss.mean())
      for arm in ('A','N'):
       w=data['weight_'+arm][q];maxima=w==w.max(axis=1)[:,None];credit=maxima/maxima.sum(axis=1)[:,None];expert_loss=-np.log(np.clip(np.where(target[:,None],Pbank[q],1-Pbank[q]),1e-12,1));row[arm+'_top_weight_loss']=float((expert_loss*credit).sum(axis=1).mean());row[arm+'_top_weight_beats_uniform_fraction']=float(((expert_loss<uniform_loss[:,None])*credit).sum(axis=1).mean());row[arm+'_top_weight_ties']=int((maxima.sum(axis=1)>1).sum())
     contexts.append(row)
  del grid
 annual=pd.DataFrame(annual);daily=pd.DataFrame(daily)
 if len(annual)!=90 or len(daily)!=32880 or len(u_checks)!=9:raise ValueError('incomplete evaluation matrix')
 linked=engine.linked(annual,daily)
 if len(linked)!=30:raise ValueError('incomplete linked accounts')
 annual.to_csv(out/'annual_metrics.csv',index=False,float_format='%.17g');linked.to_csv(out/'linked_metrics.csv',index=False,float_format='%.17g');_mean(annual,['fold','arm']).to_csv(out/'annual_means.csv',index=False,float_format='%.17g');_mean(linked,['arm']).to_csv(out/'linked_means.csv',index=False,float_format='%.17g');daily.to_csv(out/'daily_returns.csv.gz',index=False,float_format='%.17g',compression='gzip')
 tables={'entry_groups.csv':entries,'forecast_scores.csv':scores,'reliability.csv':reliability,'match_summary.csv':matches,'trade_matching.csv':matching,'first_divergence.csv':examples,'diversity.csv':div,'routing.csv':routers,'influence.csv':effects,'context.csv':contexts,'U_reproduction.csv':u_checks}
 for name,rows in tables.items():_rows(rows,out,name)
 pair=paired.compute(daily,out)
 if len(pair)!=33:raise ValueError('invalid paired table')
 from verify_daily import check
 independent=check(out/'daily_returns.csv.gz',out/'paired.csv')
 names=['annual_metrics.csv','linked_metrics.csv','annual_means.csv','linked_means.csv','daily_returns.csv.gz','paired.csv','paired_seed_year.csv','single_day_influence.csv',*tables]
 receipt={'status':'pass','config_sha256':cfg_hash,'annual_accounts':len(annual),'linked_accounts':len(linked),'daily_rows':len(daily),'paired_rows':len(pair),'U_verified':len(u_checks),'independent_daily':independent,'sha256':{name:sha(out/name) for name in names}}
 temp=out/'EVALUATION_COMMIT.json.tmp';temp.write_text(json.dumps(receipt,sort_keys=True,indent=2,allow_nan=False)+'\n');os.replace(temp,out/'EVALUATION_COMMIT.json');return receipt

def fixture(outdir):
 """Exercise core evaluator primitives on synthetic input, never a production receipt.

 This is deliberately not a replacement for a driver-level end-to-end fixture.
 """
 from paths import run_account
 out=Path(outdir).resolve()
 if out==P.resolve() or P.resolve() in out.parents:raise ValueError('fixture must be isolated from the real experiment')
 out.mkdir(parents=True,exist_ok=False)
 lo=1672531200000;hi=lo+86400000;guard=1704067200000;t=np.arange(lo,hi,60000,dtype=np.int64);b=np.full(len(t),.4);p=np.full(len(t),.5);p[1]=.7;p[13]=.4;groups=np.zeros(len(t),dtype=np.int8);grid=np.full(864000,100.);grid[775:]=101.
 kw=dict(pilot=True,lo=lo,hi=hi,guard_end=guard,t=t,b=b,p=p,groups=groups,grid=grid,cutoff=.15,decimal_direction=lambda a,b:0)
 r,tr,receipt,_=run_account(out/'account',(1,42,'N'),'fixture-only',**kw)
 funnel=_entry_counts({'fold':1,'year':2023,'seed':42,'arm':'N'},r,tr,.15);summary,matching,_=match('N','A',r,r,tr,tr,.15)
 result,_=score(b,p,np.zeros(len(t),dtype=np.int8),np.ones(len(t),dtype=bool),cutoff=.15)
 Pbank=np.repeat(p[:,None],4,axis=1);m={'all':np.ones(len(t),dtype=bool)}
 ds=diversity(Pbank,m,{});rs=routing(Pbank,{'K':np.full(4,.25)},m,{})
 if receipt['status']!='pass' or summary['left_only'] or summary['right_only'] or result['observed']!=len(t) or not all(v['duplicate'] for v in ds):raise ValueError('fixture evaluation mismatch')
 obj={'fixture_only':True,'status':'pass','account_receipt':receipt['status'],'funnel_groups':len(funnel),'matching_categories':len(matching),'scored':result['observed'],'diversity_pairs':len(ds),'router_rows':len(rs),'scope':'core evaluation primitives; does not cover production evaluator orchestration'}
 (out/'fixture_evaluation.json').write_text(json.dumps(obj,indent=2)+'\n');return obj
