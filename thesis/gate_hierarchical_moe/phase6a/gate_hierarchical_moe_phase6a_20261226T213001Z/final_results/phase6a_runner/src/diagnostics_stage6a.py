"""Post-lock aggregate matching and per-head diagnostic calculations."""
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
import scope6a
import numpy as np
import contribution6a,dependence6a,diversity6a,production6a,runtime6a,store6a,trade6a
from registry6a import Key,POLICIES
ROOT=Path(__file__).resolve().parents[2];B=scope6a.parent5b(ROOT);H=scope6a.parent5a(ROOT);PAIRS=(('P-G','P','G'),('P-GC','P','GC'),('GC-G','GC','G'),('H-G','H','G'),('S-G','S','G'),('S-H','S','H'),('P-S','P','S'))
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(1048576),b''):h.update(x)
 return h.hexdigest()
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design,config=production6a.configuration();lock=ROOT/'receipts/ACCOUNT_LOCK.json';score=ROOT/'receipts/SCORING_VERIFIED.json';lock_data=json.loads(lock.read_text());sr=json.loads(score.read_text())
 if lock_data.get('status')!=scope6a.status('pass_all_45_accounts_locked') or sr.get('status')!=scope6a.status('pass_post_lock_scoring') or sr.get('account_lock_sha256')!=sha(lock):raise ValueError('post-lock scoring required')
 binding={'design_sha256':design,'config_sha256':config,'account_lock_sha256':sha(lock),'scoring_receipt_sha256':sha(score)};folder=ROOT/'diagnostics/aggregate';prior=store6a.verify(folder,'phase6a_diagnostics','aggregate',binding)
 if prior is not None:
  if prior.get('status')!=scope6a.status('pass_aggregate_diagnostics') or len(prior.get('cells',[]))!=9:raise ValueError('stale diagnostics')
  return prior
 parent,Upstream=runtime6a.parent(guard);cells=[];support=[]
 for fold in (1,2,3):
  ff=ROOT/'forecasts'/f'fold{fold}';fb=json.loads((ff/'binding.json').read_text());forecasts=store6a.verify_arrays(ff,'phase6a_forecast',f'fold{fold}',fb);fitpath=ROOT/'fits'/f'fold{fold}';fitb=json.loads((fitpath/'binding.json').read_text());fit=store6a.verify(fitpath,'phase6a_fit',f'fold{fold}',fitb)
  if forecasts is None or fit is None or fb.get('design_sha256')!=design or fitb.get('design_sha256')!=design or fb.get('fit_commit_sha256')!=sha(fitpath/'COMMIT.json'):raise ValueError('diagnostic fit or forecast binding')
  t=forecasts['timestamp'];P=forecasts['probabilities'];heads=forecasts['heads'];year=2022+fold;lo=int(datetime(year,1,1,tzinfo=timezone.utc).timestamp()*1000);end=int(datetime(year+1,1,1,tzinfo=timezone.utc).timestamp()*1000)
  if end>1767225600000:raise ValueError('reserved evaluation boundary')
  labels=parent.labels(t,lo,end,end);ts=labels['timestamp'];pos=np.searchsorted(t,ts)
  if not np.array_equal(ts,t[t+600200<end]) or not np.array_equal(t[pos],ts):raise ValueError('bounded label alignment')
  y=np.zeros(len(t));hit=np.zeros(len(t),bool);eligible=labels['observed']&np.isin(labels['outcome'],[1,2]);hit[pos]=eligible;y[pos]=(labels['outcome']==1).astype(float)
  qs=H/'hmm'/f'fold{fold}'/'filtered.npz';qm=json.loads((qs.parent/'FILTERED.json').read_text())
  if qm['arrays_sha256']!=sha(qs) or fb.get('state_sha256')!=sha(qs):raise ValueError('diagnostic HMM binding')
  with np.load(qs,allow_pickle=False) as z:qt=z['timestamp'];q=z['q']
  qi=np.searchsorted(qt,t)
  if np.any(qi>=len(qt)) or not np.array_equal(qt[qi],t):raise ValueError('diagnostic state clock')
  q=q[qi];parts=[];times=[]
  for month in range(1,13):
   name=f'{year:04d}-{month:02d}';p=B/'features'/f'{name}.npz';r=json.loads((B/'receipts/features'/f'{name}.json').read_text())
   if sha(p)!=r['output_sha256'] or fb['monthly_signal_sha256'][month-1]!=r['output_sha256']:raise ValueError('diagnostic signal binding')
   with np.load(p,allow_pickle=False) as z:parts.append(z[f'signal_fold{fold}']);times.append(z['timestamp'])
  if not np.array_equal(np.concatenate(times),t):raise ValueError('diagnostic signal clock')
  signals=np.concatenate(parts);eligible_clock=t+600200<end;dominant=np.argmax(q,axis=1);summary={'fold':fold,'posterior_mass':np.mean(q,axis=0).tolist(),'dominant_state_counts':np.bincount(dominant,minlength=6).tolist(),'state_switches':int(np.count_nonzero(dominant[1:]!=dominant[:-1])),'experts':[]}
  for j in range(6):
   active=(signals[:,j]!=0)&eligible_clock;item={'expert':j+1,'active_origins':int(active.sum()),'state_weighted_active_mass':np.sum(q[active],axis=0).tolist(),'P_mean_absolute_change_from_G':float(np.mean(abs(heads[active,3,j]-heads[active,0,j]))) if np.any(active) else None}
   for name,kind in (('H','H'),('S','S'),('P','S')):
    bad=np.asarray([next(x for x in fit['support_records'] if x['kind']==kind and x['expert']==j+1 and x['state']==k)['reason']!='supported' for k in range(6)]);item[name+'_fallback_mass_fraction']=float(np.mean(q[active][:,bad].sum(axis=1))) if np.any(active) else None
   gprob=heads[:,0,j];pprob=heads[:,3,j];ga=gprob!=.5;pa=pprob!=.5;item.update({'global_gain':fit['global'][j],'P_distinct_state_gains':len(set(fit['pooled'][j])),'P_nonzero_state_gains':int(np.count_nonzero(np.asarray(fit['pooled'][j]))),'global_neutral_to_P_active_origins':int(np.count_nonzero(eligible_clock&~ga&pa)),'global_active_to_P_neutral_origins':int(np.count_nonzero(eligible_clock&ga&~pa)),'P_head_exact_neutral_origins':int(np.count_nonzero(eligible_clock&~pa)),'global_zero_revived_in_P_states':bool(fit['global'][j]==0 and np.any(np.asarray(fit['pooled'][j])>0))})
   hs=[next(x for x in fit['support_records'] if x['kind']=='H' and x['expert']==j+1 and x['state']==k)['reason']=='supported' for k in range(6)];ss=[next(x for x in fit['support_records'] if x['kind']=='S' and x['expert']==j+1 and x['state']==k)['reason']=='supported' for k in range(6)];item['supported_H_states']=int(sum(hs));item['supported_S_states']=int(sum(ss));item['supported_intersection_states']=int(sum(a and b for a,b in zip(hs,ss)));summary['experts'].append(item)
  summary['diversity']={}
  for policy in POLICIES:
   hi={'G':0,'GC':0,'H':1,'S':2,'P':3}[policy];hv=heads[:,hi,:]
   if policy=='GC':hv=.5+float(fit['alpha']['alpha'])*(hv-.5)
   summary['diversity'][policy]=diversity6a.summary(t[eligible_clock],signals[eligible_clock],hv[eligible_clock],hit[eligible_clock],y[eligible_clock])
  support.append(summary)
  for seed in (42,43,44):
   if guard() is not True:raise RuntimeError('lost resource guard')
   u=Upstream(fold,seed,seed,'X1','A');v=parent.evaluation(u);b=v.b
   if not np.array_equal(t,v.t):raise ValueError('diagnostic breakout clock')
   be=np.where(t+600200<end,b,0.);accounts={}
   for policy in POLICIES:
    key=Key(fold,seed,policy);fp=ROOT/'accounts'/key.name;ab=json.loads((fp/'binding.json').read_text());out=store6a.verify_arrays(fp,'phase6a_annual_account',key.name,ab)
    if out is None or ab.get('design_sha256')!=design or ab.get('config_sha256')!=config or ab.get('forecast_commit_sha256')!=sha(ff/'COMMIT.json'):raise ValueError('diagnostic account binding '+key.name)
    if not np.array_equal(out['calls'],contribution6a.calls(be,P[:,POLICIES.index(policy)])):raise ValueError('diagnostic calls mismatch '+key.name)
    accounts[policy]=out
   pairs={name:trade6a.compare(t,accounts[left],accounts[right]) for name,left,right in PAIRS};summaries={name:trade6a.summarize(t,accounts[name]) for name in POLICIES};ablations={};screened=hit&(be>=.2);cross={}
   for name,left,right in PAIRS:
    l=accounts[left]['calls'];rr=accounts[right]['calls'];la=accounts[left]['available'];ra=accounts[right]['available'];categories={'both_zero':(l==0)&(rr==0),'same_nonzero':(l==rr)&(l!=0),'left_only':(l!=0)&(rr==0),'right_only':(l==0)&(rr!=0),'opposite':(l!=0)&(rr!=0)&(l!=rr)};cross[name]={}
    for category,cm in categories.items():cross[name][category]={'both_available':int(np.count_nonzero(cm&la&ra)),'left_only_available':int(np.count_nonzero(cm&la&~ra)),'right_only_available':int(np.count_nonzero(cm&~la&ra)),'neither_available':int(np.count_nonzero(cm&~la&~ra))}
    if sum(sum(x.values()) for x in cross[name].values())!=len(t):raise ValueError('availability crosstab')
   confidence={name:{'mean_absolute_from_neutral':float(np.mean(abs(P[:,j]-.5))),'screened_origins':int(np.count_nonzero(be>=.2)),'eligible_origins':int(np.count_nonzero(t+600200<end)),'nonzero_calls':int(np.count_nonzero(accounts[name]['calls'])),'fills':len(accounts[name]['trades']),'exposed_origins':int(np.count_nonzero(accounts[name]['position']))} for j,name in enumerate(POLICIES)};pc=accounts['P']['calls'];gc=accounts['GC']['calls'];confidence['P_vs_GC']={'different_raw_calls':int(np.count_nonzero(pc!=gc)),'confidence_changes_without_direction_flip':int(np.count_nonzero((pc==gc)&(abs(P[:,4]-.5)!=abs(P[:,1]-.5))))}
   for policy in POLICIES:
    ix={'G':0,'GC':0,'H':1,'S':2,'P':3}[policy];alpha=float(fit['alpha']['alpha']) if policy=='GC' else 1.;head=heads[:,ix];avail=accounts[policy]['available'];base=contribution6a.mixture(head,alpha)
    if not np.array_equal(base,P[:,POLICIES.index(policy)]):raise ValueError('ablation baseline forecast mismatch '+policy)
    ablations[policy]={'neutral':contribution6a.ablate(head,alpha,be,avail,screened,y,timestamp=t)}
    if policy in ('H','S','P'):ablations[policy]['global_replacement']=contribution6a.ablate(head,alpha,be,avail,screened,y,replacement=heads[:,0],timestamp=t)
   day=((t-lo)//86400000).astype(int);activity=np.bincount(day[screened],minlength=(end-lo)//86400000);total=int(activity.sum());ordered=np.sort(activity)[::-1];concentration={str(n):float(ordered[:n].sum()/total) if total else None for n in (1,10,30)}
   cells.append({'fold':fold,'seed':seed,'pairs':pairs,'availability_call_crosstab':cross,'confidence_and_exposure':confidence,'account_summaries':summaries,'ablations':ablations,'screened_hits':int(screened.sum()),'screened_hit_top_date_shares':concentration,'zero_hit_dates':int(np.count_nonzero(activity==0))});print(json.dumps({'stage':'aggregate_diagnostics','fold':fold,'seed':seed}),flush=True)
  parent._label_unchanged()
 if len(cells)!=9:raise ValueError('diagnostic cell count')
 cf=ROOT/'numeric/canonical';cb=json.loads((cf/'binding.json').read_text());canonical=store6a.verify_arrays(cf,'phase6a_canonical','canonical',cb)
 if canonical is None or sha(cf/'COMMIT.json')!=lock_data['canonical_commit_sha256']:raise ValueError('diagnostic canonical binding')
 dependence=dependence6a.compute(canonical['daily'])
 out={'status':scope6a.status('pass_aggregate_diagnostics'),'cells':cells,'support_and_state':support,'dependence':dependence,'limits':'Counterfactual head ablations concern raw calls and predictions, not replayed portfolio returns; trade matching is descriptive.'};store6a.commit(folder,'phase6a_diagnostics','aggregate',binding,out);return store6a.verify(folder,'phase6a_diagnostics','aggregate',binding)
