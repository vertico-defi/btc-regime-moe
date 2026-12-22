"""Evaluate authenticated Phase 3B accounts only after the 81 replays commit."""
import json,math,os
from pathlib import Path
import numpy as np,pandas as pd
from scipy.special import expit,logit
import engine,phase3b_paired
from phase3b_registry import ARMS,FOLDS,SEEDS,TASKS
from phase3b_run_paths import P,P1,P2,P3A,resolver,year_grid,load_stream,identity
from phase3b_reader import read_phase3b
from phase3b_match import match
from phase3b_training import start_states,System
from diagnostics_phase3a import diversity,routing
from phase3b_context import context_rows
from clock import make_parts,supervised_mask
from evaluation_labels import labels_for_purged
from forecast_scoring import score
from fit_core import sha

def write(rows,out,name):pd.DataFrame(rows).to_csv(out/name,index=False,float_format='%.17g')
def mean(frame,keys):
 numeric=[c for c in frame.select_dtypes(include=[np.number]).columns if c not in keys and c!='seed']
 return frame.groupby(keys,as_index=False,sort=True)[numeric].agg(lambda v:float(np.mean(v.to_numpy(dtype=float))))

def check_reference(fold,seed,arm,r,tr,root,oldarm):
 old=root/f'runs/fold{fold}_seed{seed}/{oldarm}';mark=engine.get(old/'COMMIT.json');ref=engine.get(old/'COMPLETE.json')
 if engine.sha(old/'COMPLETE.json')!=mark['account_sha256'] or engine.sha(old/'decision_trace.npz')!=ref['trace_sha256'] or not ref['complete'] or ref['pilot']:raise ValueError('control provenance mismatch')
 oldcfg=root/'CONFIG_FROZEN.json';cfg_hash=sha(oldcfg);expected_cfg='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8' if root==P3A else 'dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5'
 if cfg_hash!=expected_cfg:raise ValueError('control reference configuration mismatch')
 if root==P3A:
  name=f'data/fold{fold}_seed{seed}_E.npz';stream_hash=json.loads(oldcfg.read_text())['artifact_sha256'][name]
 else:
  name=f'data/fold{fold}_seed{seed}_streams.npz';entries=json.loads((root/'review/E_stream_verification.json').read_text())['records'];items=[x for x in entries if (x['fold'],x['seed'])==(fold,seed)]
  if len(items)!=1:raise ValueError('control stream verification receipt mismatch')
  stream_hash=items[0]['stream_sha256']
 if sha(root/name)!=stream_hash:raise ValueError('control reference stream checksum mismatch')
 pre=json.loads((P/'review/preflight.json').read_text());q=[x for x in pre['streams'] if (x['fold'],x['seed'])==(fold,seed)]
 if len(q)!=1:raise ValueError('control cutoff identity mismatch')
 source={'stream_sha256':stream_hash,'lo':ref['start'],'hi':ref['end'],'guard_end':ref['guard_end'],'cutoff':q[0]['cutoff']}
 if identity(cfg_hash,(fold,seed,oldarm),source,False)!=mark['input_hash'] or ref['frozen_sha256']!=mark['input_hash']:raise ValueError('control fingerprint mismatch')
 for key in ('trades','events','daily_returns','turnover','equity','minimum_equity','maximum_equity','cash_recovered_days'):
  if engine.clean(r[key])!=engine.clean(ref[key]):raise ValueError(f'control economics mismatch: {fold} {seed} {arm} {key}')
 oldtr=engine.load(old/'decision_trace.npz')
 for key in ('timestamp','B','direction','position','pending','equity','scheduled','flat_opportunity','order'):
  if not np.array_equal(tr[key],oldtr[key]):raise ValueError(f'control trace mismatch: {fold} {seed} {arm} {key}')
 return {'fold':fold,'seed':seed,'arm':arm,'reference_arm':oldarm,'reference_phase':root.name,'status':'pass','economic_and_decision_trace_equal':True}

def entry_counts(base,r,tr,cutoff):
 b=tr['B'];p=tr['direction'];g=tr['group'];scheduled=tr['scheduled'];flat=tr['flat_opportunity'];order=tr['order'];bp=b>=cutoff;dp=(p>=.55)|(p<=.45);out=[];slots=tr['timestamp']//100
 for group in (-1,0,1,2,3,4):
  q=np.ones(len(g),dtype=bool) if group==-1 else g==group;post=q&scheduled
  def matches(slot):
   j=np.searchsorted(slots,int(slot)-1)
   if j>=len(g) or slots[j]!=int(slot)-1:raise ValueError('trade not on decision clock')
   return group==-1 or g[j]==group
  idx=[x for x in r['trades'] if matches(x['entry_slot'])];cancellations=sum(1 for ev in r['events'] if ev[1]=='cancel_entry' and matches(ev[0]))
  row=dict(base,group=group,scheduled_minutes=(r['end']-r['start'])//60000 if group==-1 else None,eligible=int(q.sum()),calendar_permitted=int(post.sum()),breakout_pass=int((q&bp).sum()),breakout_pass_post=int((post&bp).sum()),direction_pass=int((q&dp).sum()),direction_pass_post=int((post&dp).sum()),joint_pass=int((q&bp&dp).sum()),joint_pass_post=int((post&bp&dp).sum()),flat_opportunities=int((post&flat).sum()),orders=int((q&order).sum()),cancellations=cancellations,fills=len(idx),exposure_decisions=int((q&(tr['position']!=0)).sum()),held_seconds=sum(int(x['exit_slot'])-int(x['entry_slot']) for x in idx)/10.)
  if row['orders']!=row['fills']+row['cancellations']:raise ValueError('entry funnel does not reconcile')
  for reason in ('hit','timeout','gap'):
   part=[x for x in idx if x['reason']==reason];row[reason+'_count']=len(part);row[reason+'_log_growth']=math.fsum(math.log1p(x['return']) for x in part);row[reason+'_mean_log_bp']=(1e4*row[reason+'_log_growth']/len(part) if part else None)
  row['gap_zeroed_log_growth']=row['hit_log_growth']+row['timeout_log_growth'];out.append(row)
 total=math.fsum(out[0][reason+'_log_growth'] for reason in ('hit','timeout','gap'))
 if not math.isclose(total,math.log(r['equity']),abs_tol=2e-10,rel_tol=0) or not math.isclose(math.fsum(sum(row[reason+'_log_growth'] for reason in ('hit','timeout','gap')) for row in out[1:]),total,abs_tol=2e-10,rel_tol=0):raise ValueError('exit attribution mismatch')
 return out

def probability_shifts(data,masks,base):
 call=lambda x:np.where(x>=.55,1,np.where(x<=.45,-1,0));out=[];p0=data['p_Ff']
 for arm in ('Aj','Nj'):
  main=data['p_'+arm];own=data['P_'+arm].mean(axis=1);left=main-p0;right=(main-own)+(own-p0)
  if not np.allclose(left,right,rtol=0,atol=2e-15):raise ValueError('joint probability decomposition mismatch')
  for subset,q in masks.items():out.append(dict(base,arm=arm,subset=subset,kind='decomposition',origins=int(q.sum()),mean_signed_change=float(left[q].mean()),mean_abs_change=float(np.abs(left[q]).mean()),mean_gate_component=float((main-own)[q].mean()),mean_expert_component=float((own-p0)[q].mean())))
 for left,right in (('Nj','Aj'),('Nj','Nf'),('Nj','Fj'),('Nj','Sj'),('Nj','Ff'),('Nj','U'),('Nf','Af'),('Aj','Af'),('Fj','Ff')):
  x=data['p_'+left];y=data['p_'+right]
  for subset,q in masks.items():
   a=call(x[q]);b=call(y[q]);row=dict(base,subset=subset,kind='comparison',comparison=left+'-'+right,origins=int(q.sum()),mean_signed_change=float((x[q]-y[q]).mean()),mean_abs_change=float(np.abs(x[q]-y[q]).mean()),sign_changes=int(((x[q]-.5)*(y[q]-.5)<0).sum()),threshold_changes=int((a!=b).sum()),opposing_calls=int((a*b==-1).sum()))
   for i in (-1,0,1):
    for j in (-1,0,1):row[f'left_{i}_right_{j}']=int(((a==i)&(b==j)).sum())
   out.append(row)
 return out

def bank_loss_rows(base,period,bank,mask,obs,y):
 selected=mask&obs&np.isin(y,[1,2]);p=bank[selected];target=(y[selected]==1);out=[]
 if not len(p):return [dict(base,period=period,hit_support=0)]
 eps=1e-12;loss=-np.log(np.clip(np.where(target[:,None],p,1-p),eps,1));uniform=p.mean(axis=1);ul=-np.log(np.clip(np.where(target,uniform,1-uniform),eps,1));errors=target[:,None]-p
 for i in range(4):
  out.append(dict(base,period=period,kind='expert',expert=f'E{i+1}',hit_support=len(p),log_loss=float(loss[:,i].mean()),uniform_log_loss=float(ul.mean()),difference_from_uniform=float(loss[:,i].mean()-ul.mean())))
 for i in range(4):
  for j in range(i+1,4):
   corr=float(np.corrcoef(errors[:,i],errors[:,j])[0,1]) if np.std(errors[:,i])>0 and np.std(errors[:,j])>0 else None
   out.append(dict(base,period=period,kind='pair',expert=f'E{i+1}',expert_right=f'E{j+1}',hit_support=len(p),residual_correlation=corr))
 return out

def fit_rows(fold,seed,states):
 rows=[]
 for arm in TASKS:
  root=P/f'fits/fold{fold}_seed{seed}/{arm}';meta=json.loads((root/'COMMIT.json').read_text());start=System(fold,seed,arm,states)
  with np.load(root/'selected.npz',allow_pickle=False) as z:
   components={}
   for k,v in start.state_dict().items():
    component='bank' if k.startswith('bank.') else 'gate' if k.startswith('router.') else 'single';components[component]=components.get(component,0.)+float(np.square(z[k]-v.detach().numpy()).sum())
   movement={name:math.sqrt(v) for name,v in components.items()};distance=math.sqrt(sum(components.values()))
  h=meta['history'];selected=h[meta['best_epoch']];prefix_count=0;prefix_max=None
  if arm in ('Af','Nf'):
   prior=P3A/f'allocators/fold{fold}_seed{seed}/{arm[0]}/COMMIT.json';rel=prior.relative_to(P3A).as_posix();cfg=json.loads((P3A/'CONFIG_FROZEN.json').read_text())
   if sha(prior)!=cfg['artifact_sha256'][rel]:raise ValueError('Phase 3A gate history mismatch')
   old=json.loads(prior.read_text())['history'];prefix_count=min(len(old),len(h)-1);differences=[abs(h[i+1]['validation_loss']-old[i]['validation_loss']) for i in range(prefix_count)];prefix_max=max(differences,default=0.)
   if prefix_max>1e-8:raise ValueError('frozen gate matched validation prefix mismatch')
  rows.append({'fold':fold,'seed':seed,'arm':arm,'fit_hits':meta['fit_hits'],'validation_hits':meta['validation_hits'],'epoch_zero_training_loss':h[0]['train_loss'],'epoch_zero_validation_loss':h[0]['validation_loss'],'selected_validation_loss':selected['validation_loss'],'selected_training_loss':selected['train_loss'],'best_epoch':meta['best_epoch'],'final_epoch':meta['final_epoch'],'epoch_zero_won':meta['epoch_zero_won'],'cap_hit':meta['cap_hit'],'updates':meta['updates'],'selected_parameter_l2_movement':distance,'selected_bank_l2_movement':movement.get('bank',0.),'selected_gate_l2_movement':movement.get('gate',0.),'selected_single_l2_movement':movement.get('single',0.),'phase3a_matched_epochs':prefix_count,'phase3a_matched_validation_max_abs':prefix_max})
 return rows

def evaluate():
 cfg=P/'CONFIG_FROZEN.json';cfg_hash=sha(cfg);production=json.loads((P/'review/production_complete.json').read_text())
 if production.get('status')!='pass' or production.get('config_sha256')!=cfg_hash or production.get('accounts')!=81:raise ValueError('81 verified production accounts required')
 out=P/'review';out.mkdir(exist_ok=True);exact=resolver();annual=[];daily=[];entries=[];scores=[];reliability=[];matching=[];matches=[];examples=[];div=[];routers=[];effects=[];controls=[];learning=[];lossrows=[];contexts=[];zero_controls=[]
 features=P2/'data/development_features.npz';labels=P2/'data/training_labels.npz'
 if sha(features)!='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff' or sha(labels)!='4da678aa0bc328e841332ca6979ed0a106ef953bb51441e137d66c6e0f65fcd9':raise ValueError('evaluation data checksum')
 with np.load(features,allow_pickle=False) as z:feature_t=z['timestamp'];feature_vol=z['log_v'];feature_T=z['T'];feature_Z=z['Z']
 with np.load(labels,allow_pickle=False) as z:label_t=z['timestamp'];label_obs=z['label_observed'];label_y=z['outcome']
 splits=json.loads((P1/'split_manifest.json').read_text())
 for fold in FOLDS:
  parts=make_parts(splits['folds'][fold-1]);fitlo,fithi=parts['A_fit'];fitmask=(feature_t>=fitlo)&(feature_t<fithi);fitvol=feature_vol[fitmask];edges=np.quantile(fitvol,[1/3,2/3]);transform=json.loads((P1/f'runs/phase1/fold{fold}_seed42/transforms.json').read_text());fit_raw=np.column_stack((fitvol,np.abs(feature_T[fitmask]),np.abs(feature_Z[fitmask])));fit_h=(fit_raw-np.asarray(transform['mean']))/np.maximum(np.asarray(transform['std']),1e-8);h_edges=np.quantile(fit_h,[1/3,2/3],axis=0).T
  first=load_stream(fold,42,'U');lo=first['lo'];hi=first['guard_end'];grid=year_grid(lo,hi);keep,obs,y=labels_for_purged(first['timestamp'],lo,hi);full_obs=np.zeros(len(keep),dtype=bool);full_obs[keep]=obs;full_y=np.full(len(keep),-1,dtype=np.int8);full_y[keep]=y
  for seed in SEEDS:
   base={'fold':fold,'year':2022+fold,'seed':seed};source=P/f'data/fold{fold}_seed{seed}_E.npz';marker=json.loads(source.with_name(source.stem+'_COMMIT.json').read_text())
   if sha(source)!=marker['sha256']:raise ValueError('E stream hash mismatch')
   with np.load(source,allow_pickle=False) as z:data={k:z[k] for k in z.files}
   t=data['timestamp'];sample=load_stream(fold,seed,'U');cutoff=sample['cutoff'];bp=data['B']>=cutoff;scheduled=t+600200<hi;masks={'eligible':np.ones(len(t),bool),'calendar_permitted':scheduled,'breakout_pass':bp}
   states,_=start_states(fold,seed);learning.extend(fit_rows(fold,seed,states))
   feature_ix=np.searchsorted(feature_t,t)
   if np.any(feature_ix>=len(feature_t)) or not np.array_equal(feature_t[feature_ix],t):raise ValueError('E context feature join mismatch')
   for name in ('P0','P_Fj','P_Aj','P_Nj'):
    div.extend(diversity(data[name],masks,dict(base,bank=name)));lossrows.extend(bank_loss_rows(dict(base,bank=name),'E',data[name],keep,full_obs,full_y))
   for arm,bank_name in (('Ff','P0'),('Af','P0'),('Nf','P0'),('Fj','P_Fj'),('Aj','P_Aj'),('Nj','P_Nj')):
    weights=np.full(4,.25) if arm in ('Ff','Fj') else data['weight_'+arm];contexts.extend(context_rows(dict(base,arm=arm,bank=bank_name),'E',data['h'],data[bank_name],weights,feature_vol[feature_ix],edges,h_edges,keep,full_obs,full_y))
   routers.extend(routing(data['P0'],{a:data['weight_'+a] for a in ('Af','Nf','Aj','Nj')},masks,base));effects.extend(probability_shifts(data,masks,base))
   full=P/f'data/fold{fold}_seed{seed}_inference.npz';fullmeta=json.loads(full.with_name(full.stem+'_COMMIT.json').read_text())
   if sha(full)!=fullmeta['sha256']:raise ValueError('B validation inference checksum')
   with np.load(full,allow_pickle=False) as z:
    bt=z['timestamp'];a,b=parts['B_validation'];q=(bt>=a)&(bt<b);btime=bt[q];fi=np.searchsorted(feature_t,btime)
    if np.any(fi>=len(feature_t)) or not np.array_equal(feature_t[fi],btime):raise ValueError('B validation feature join mismatch')
    selected=np.flatnonzero(supervised_mask(label_t,a,b));positions=np.searchsorted(btime,label_t[selected]);valid=(positions<len(btime));valid[valid] &= btime[positions[valid]]==label_t[selected[valid]];selected=selected[valid];positions=positions[valid];bk=np.zeros(len(btime),bool);bo=np.zeros(len(btime),bool);by=np.full(len(btime),-1,dtype=np.int8);bk[positions]=True;bo[positions]=label_obs[selected];by[positions]=label_y[selected];mask={'B_validation':np.ones(len(btime),bool)}
    for bank_name in ('P0','P_Fj','P_Aj','P_Nj'):
     bank=z[bank_name][q];div.extend(diversity(bank,mask,dict(base,bank=bank_name)));lossrows.extend(bank_loss_rows(dict(base,bank=bank_name),'B_validation',bank,bk,bo,by))
    for arm,bank_name in (('Ff','P0'),('Af','P0'),('Nf','P0'),('Fj','P_Fj'),('Aj','P_Aj'),('Nj','P_Nj')):
     weights=np.full(4,.25) if arm in ('Ff','Fj') else z['weight_'+arm][q];contexts.extend(context_rows(dict(base,arm=arm,bank=bank_name),'B_validation',z['h'][q],z[bank_name][q],weights,feature_vol[fi],edges,h_edges,bk,bo,by))
    routers.extend(routing(z['P0'][q],{arm:z['weight_'+arm][q] for arm in ('Af','Nf','Aj','Nj')},mask,base))
   accounts={};traces={}
   for arm in ARMS:
    key=(fold,seed,arm);stream=load_stream(*key);fp=identity(cfg_hash,key,stream,False)
    r,tr,_=read_phase3b(P/f'runs/fold{fold}_seed{seed}/{arm}',key,fp,pilot=False,lo=lo,hi=hi,guard_end=hi,t=stream['timestamp'],b=stream['B'],p=stream['direction'],groups=stream['group'],grid=grid,cutoff=stream['cutoff'],decimal_direction=exact)
    annual.append(engine.measure(r,'phase3b'))
    for row in r['daily_returns']:daily.append(dict(fold=fold,seed=seed,arm=arm,cell='phase3b',**row))
    if len(r['daily_returns'])!=(366 if fold==2 else 365):raise ValueError('incorrect day count')
    entries.extend(entry_counts(dict(base,arm=arm),r,tr,stream['cutoff']))
    cal=json.loads((P/f'calibration/fold{fold}_seed{seed}_{arm}.json').read_text())['calibration'];x=logit(np.clip(stream['direction'],1e-12,1-1e-12));calp=np.where(stream['direction']==.5,.5,expit(float(cal['slope'])*x))
    for mode,prob in (('raw',stream['direction']),('C_calibrated_score_only',calp)):
     for sub,subset in (('all',keep),('B_pass',keep&bp),('B_fail',keep&~bp)):
      result,bins=score(stream['B'],prob,full_y,full_obs,subset,cutoff=stream['cutoff']);scores.append(dict(base,arm=arm,mode=mode,subset=sub,**result));reliability.extend(dict(base,arm=arm,mode=mode,subset=sub,**v) for v in bins)
    accounts[arm]=r;traces[arm]=tr
    if arm in ('Ff','Sf','U'):controls.append(check_reference(fold,seed,arm,r,tr,P3A,{'Ff':'F','Sf':'S','U':'U'}[arm]))
    if arm=='U':controls.append(check_reference(fold,seed,arm,r,tr,P2,'U'))
   for arm in TASKS:
    meta=json.loads((P/f'fits/fold{fold}_seed{seed}/{arm}/COMMIT.json').read_text())
    if meta['best_epoch']!=0:continue
    ref='Sf' if arm=='Sj' else 'Ff';a,b=accounts[arm],accounts[ref];ta,tb=traces[arm],traces[ref]
    for k in ('trades','events','daily_returns','turnover','equity','minimum_equity','maximum_equity','cash_recovered_days'):
     if engine.clean(a[k])!=engine.clean(b[k]):raise ValueError(f'epoch-zero account mismatch: {fold} {seed} {arm} {k}')
    for k in ('timestamp','B','direction','position','pending','equity','scheduled','flat_opportunity','order'):
     if not np.array_equal(ta[k],tb[k]):raise ValueError(f'epoch-zero decision mismatch: {fold} {seed} {arm} {k}')
    zero_controls.append(dict(base,arm=arm,reference_arm=ref,status='pass'))
   for left,right in (('Nj','Aj'),('Nj','Nf'),('Nj','Fj'),('Nj','Sj'),('Nj','Ff'),('Nj','U'),('Nf','Af')):
    summary,rows,example=match(left,right,accounts[left],accounts[right],traces[left],traces[right],cutoff);matches.append(dict(base,**summary));matching.extend(dict(base,**x) for x in rows)
    if example is not None:examples.append(dict(base,**example))
   print('PHASE3B_EVALUATION_CELL_VERIFIED',fold,seed,flush=True)
  del grid
 annual=pd.DataFrame(annual);daily=pd.DataFrame(daily)
 if len(annual)!=81 or len(daily)!=29592 or len(controls)!=36 or len(learning)!=54 or len(matches)!=63:raise ValueError('evaluation matrix incomplete')
 linked=engine.linked(annual,daily)
 if len(linked)!=27:raise ValueError('linked accounts incomplete')
 annual.to_csv(out/'annual_metrics.csv',index=False,float_format='%.17g');linked.to_csv(out/'linked_metrics.csv',index=False,float_format='%.17g');mean(annual,['fold','arm']).to_csv(out/'annual_means.csv',index=False,float_format='%.17g');mean(linked,['arm']).to_csv(out/'linked_means.csv',index=False,float_format='%.17g');daily.to_csv(out/'daily_returns.csv.gz',index=False,float_format='%.17g',compression='gzip')
 paths=daily.sort_values(['arm','seed','day']).copy();paths['wealth']=(1+paths['return']).groupby([paths['arm'],paths['seed']]).cumprod();paths.groupby(['day','arm'],as_index=False)['wealth'].mean().rename(columns={'wealth':'mean_equity'}).to_csv(out/'mean_daily_equity.csv',index=False,float_format='%.17g')
 lossframe=pd.DataFrame(lossrows);winners=[]
 for (fold,seed,bank_name),v in lossframe[lossframe.kind=='expert'].groupby(['fold','seed','bank']):
  before=v[v.period=='B_validation'];after=v[v.period=='E']
  if len(before)!=4 or len(after)!=4:raise ValueError('bank scoring support incomplete')
  best=before.log_loss.min();ids=before.loc[np.isclose(before.log_loss,best,rtol=0,atol=1e-12),'expert'].tolist();afterbest=after.log_loss.min();afterids=after.loc[np.isclose(after.log_loss,afterbest,rtol=0,atol=1e-12),'expert'].tolist()
  for expert in ids:
   a=after[after.expert==expert].iloc[0];winners.append({'fold':fold,'seed':seed,'bank':bank_name,'validation_winner':expert,'validation_ties':len(ids),'evaluation_winner_ties':len(afterids),'remains_best':expert in afterids,'evaluation_loss':a.log_loss,'evaluation_uniform_loss':a.uniform_log_loss,'beats_uniform_on_evaluation':bool(a.log_loss<a.uniform_log_loss)})
 tables={'entry_groups.csv':entries,'forecast_scores.csv':scores,'reliability.csv':reliability,'match_summary.csv':matches,'trade_matching.csv':matching,'first_divergence.csv':examples,'diversity.csv':div,'routing.csv':routers,'influence.csv':effects,'controls.csv':controls,'learning.csv':learning,'bank_loss.csv':lossrows,'context.csv':contexts,'validation_winners.csv':winners}
 for name,rows in tables.items():write(rows,out,name)
 pd.DataFrame(zero_controls,columns=['fold','year','seed','arm','reference_arm','status']).to_csv(out/'epoch_zero_controls.csv',index=False)
 history=[]
 for oldroot,which in ((P3A,None),(P2,{'T','M'})):
  old_receipt=json.loads((oldroot/'review/EVALUATION_COMMIT.json').read_text());old_linked=oldroot/'review/linked_metrics.csv'
  if old_receipt.get('status')!='pass' or sha(old_linked)!=old_receipt['sha256']['linked_metrics.csv']:raise ValueError('historical linked metrics checksum')
  old=pd.read_csv(old_linked,float_precision='round_trip')
  if which is not None:old=old[old.arm.isin(which)].copy()
  old['historical_phase']=oldroot.name;old['comparability']='saved historical result; not a controlled comparison with Phase 3B';history.append(old)
 pd.concat(history,ignore_index=True).to_csv(out/'historical_controls.csv',index=False,float_format='%.17g')
 pair=phase3b_paired.compute(daily,out)
 if len(pair)!=39:raise ValueError('invalid paired table')
 omissions=pd.read_csv(out/'omission_sensitivities.csv');summary=omissions.groupby(['kind','contrast']).estimate.agg(['count','min','max','mean']).reset_index();summary.to_csv(out/'omission_summary.csv',index=False,float_format='%.17g')
 from phase3b_verify_daily import check
 independent=check(out/'daily_returns.csv.gz',out/'paired.csv')
 names=['annual_metrics.csv','linked_metrics.csv','annual_means.csv','linked_means.csv','daily_returns.csv.gz','mean_daily_equity.csv','paired.csv','paired_seed_year.csv','omission_sensitivities.csv','omission_summary.csv','historical_controls.csv','epoch_zero_controls.csv',*tables]
 receipt={'status':'pass','config_sha256':cfg_hash,'annual_accounts':len(annual),'linked_accounts':len(linked),'daily_rows':len(daily),'paired_rows':len(pair),'control_checks':len(controls),'fit_tasks':len(learning),'matched_pairs':len(matches),'independent_daily':independent,'sha256':{name:sha(out/name) for name in names}}
 temp=out/'EVALUATION_COMMIT.json.tmp';temp.write_text(json.dumps(receipt,sort_keys=True,indent=2,allow_nan=False)+'\n');os.replace(temp,out/'EVALUATION_COMMIT.json');return receipt
