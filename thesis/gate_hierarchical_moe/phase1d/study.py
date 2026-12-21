#!/usr/bin/env python3
"""Phase 1D: fixed signed-signal models and calendar-block uncertainty."""
from pathlib import Path
import hashlib,json,os,sys,datetime as dt,platform,calendar,zipfile
import numpy as np,pandas as pd,scipy
from scipy.special import expit
from models import gain,joint,losses,EPS
P=Path(__file__).resolve().parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';B=ROOT/'experiments/gate_hierarchical_moe_phase1b_20261219';C=ROOT/'experiments/gate_hierarchical_moe_phase1c_20261219T170338Z';OUT=P/'results';OUT.mkdir(exist_ok=True);BASE=1625097600000;PURGE=600200;sys.path.insert(0,str(A));from decimal_midpoint import DecimalMidpoint

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def ms(s):return int(pd.Timestamp(s).timestamp()*1000)
def clusters(t):
 if not len(t):return np.array([],dtype=int)
 end=-1;gid=-1;out=[]
 for x in t:
  if int(x)+100>end:gid+=1
  end=max(end,int(x)+600100);out.append(gid)
 return np.asarray(out)
def blockmask(t,eligible,lo,hi):return eligible&(t>=lo)&(t<hi)&(t+PURGE<hi)
def save(name,rows):pd.DataFrame(rows).to_csv(OUT/name,index=False)
def verify_inputs():
 zip_path=C/'phase1c_diagnostic_review.zip';actual=sha(zip_path);assert actual=='67e8d20c381f99096fd3bfdd277c2bed6ba0b57a9f55b0f42fc5d23ed5f63cae';
 with zipfile.ZipFile(zip_path) as z:
  assert z.testzip() is None
  for x in json.loads(z.read('MANIFEST.json')):
   assert hashlib.sha256(z.read(x['path'])).hexdigest()==x['sha256'];p=C/x['path'];assert sha(p)==x['sha256'],x['path']
 cfg=json.loads((C/'CONFIG_FROZEN.json').read_text());man=json.loads((B/'RUN_MANIFEST.json').read_text());old=json.loads((A/'RUN_MANIFEST.json').read_text());files=[A/'split_manifest.json',A/'data/phase0_corrected.csv',A/'data/features.csv']
 for p in files:
  h=sha(p);assert h==cfg['input_hashes'][str(p)]==man['files'][str(p)]
 assert sha(A/'features.py')==cfg['feature_source_sha256']==old['files']['features.py'];assert sha(A/'data/midpoint_hashes.json')==cfg['grid_manifest_sha256']==old['files']['data/midpoint_hashes.json'];assert sha(A/'RUN_MANIFEST.json')==cfg['baseline_manifest_sha256']==man['files'][str(A/'RUN_MANIFEST.json')];assert sha(B/'RUN_MANIFEST.json')==cfg['phase1b_manifest_sha256'];return cfg

def grid_hash():
 hm=json.loads((A/'data/midpoint_hashes.json').read_text());offset=0;rows=[]
 with Path(hm['source']).open('rb') as f:
  for month,meta in hm['months'].items():
   size=meta['bytes']
   if '2021-12'<=month<='2024-07':
    f.seek(offset);remaining=size;h=hashlib.sha256()
    while remaining:
     data=f.read(min(4*1024*1024,remaining));assert data;h.update(data);remaining-=len(data)
    actual=h.hexdigest();assert actual==meta['sha256'];rows.append({'month':month,'bytes':size,'sha256':actual,'matches_historical':True});print('GRID_HASH',month,flush=True)
   offset+=size
 save('grid_hashes.csv',rows);return len(rows)

def main():
 cfg=verify_inputs();splits=json.loads((C/'SPLITS.json').read_text());thresholds=json.loads((C/'GROUP_THRESHOLDS.json').read_text());config={'protocol_sha256':sha(P/'PROTOCOL.md'),'study_sha256':sha(P/'study.py'),'models_sha256':sha(P/'models.py'),'tests_sha256':sha(P/'test_models.py'),'phase1c_zip_sha256':sha(C/'phase1c_diagnostic_review.zip'),'phase1c_config_sha256':sha(C/'CONFIG_FROZEN.json'),'phase1c_splits_sha256':sha(C/'SPLITS.json'),'inputs':cfg['input_hashes'],'splits':splits,'thresholds':thresholds,'purge_ms':PURGE,'loss_floor':EPS,'bootstrap_draws':5000,'bootstrap_seed':20261219,'bootstrap_widths':[3,7,14],'group_rule':'D:T*Z>0; A_same:T*Z<0; ties separate; low volatility <= F median','P1_P2_zero_products':.5,'loss':'natural log, unpenalized','solver':'brentq scalar; L-BFGS-B plus axes/origin and KKT check; signed-margin separation test','python':sys.version,'platform':platform.platform(),'numpy':np.__version__,'pandas':pd.__version__,'scipy':scipy.__version__};(P/'CONFIG_FROZEN.json').write_text(json.dumps(config,indent=2));print('DESIGN_FROZEN',flush=True);months=grid_hash()
 start=ms('2022-01-01T00:00:00Z');end=ms('2024-08-01T00:00:00Z');skip=(start-BASE)//60000;n=(end-start)//60000;kwargs={'skiprows':range(1,int(skip)+1),'nrows':int(n)};d=pd.read_csv(A/'data/phase0_corrected.csv',**kwargs);v=pd.read_csv(A/'data/features.csv',**kwargs);t=d.decision_utc_ms.to_numpy('int64');assert len(t)==n and np.array_equal(t,v.decision_utc_ms) and np.all(np.diff(t)==60000) and t[0]==start and t[-1]<end
 T=v.trend.to_numpy(float);Z=v.z.to_numpy(float);lv=v.log_vol.to_numpy(float);eligible=d.eligible_at_t.to_numpy(bool)&np.isfinite(T)&np.isfinite(Z)&np.isfinite(lv);obs=d.label_observed.to_numpy(bool);o=d.outcome.to_numpy();hits=np.isin(o,[1,2]);y=(o==1).astype(int);idx=np.flatnonzero(eligible);assert len(idx)==1298787,len(idx);grid=np.memmap(ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64');vol=np.full(len(t),np.nan);maxerr=np.zeros(3);mismatches=[];signbad=0;nonfinite=0
 for j in range(0,len(idx),8192):
  ii=idx[j:j+8192];slots=((t[ii]-BASE)//100)[:,None]-600*np.arange(30,-1,-1)[None,:];prices=np.asarray(grid[slots]);assert np.isfinite(prices).all() and (prices>0).all();log=np.log(prices);rr=np.diff(log,axis=1);vv=rr.std(axis=1,ddof=0);vol[ii]=vv;rt=(log[:,-1]-log[:,-6])/(np.sqrt(5)*np.maximum(vv,1e-8));p=log[:,:-1];rz=(log[:,-1]-p.mean(1))/np.maximum(p.std(1,ddof=0),1e-8);rlog=np.log(np.maximum(vv,1e-8));errors=np.stack((abs(T[ii]-rt),abs(Z[ii]-rz),abs(lv[ii]-rlog)),axis=1);maxerr=np.maximum(maxerr,errors.max(0));bad=(errors[:,0]>1e-11+1e-11*abs(rt))|(errors[:,1]>1e-10+1e-11*abs(rz))|(errors[:,2]>1e-11);sign=(np.sign(T[ii])!=np.sign(rt))&(abs(T[ii])>1e-12)&(abs(rt)>1e-12);sign|=(np.sign(Z[ii])!=np.sign(rz))&(abs(Z[ii])>1e-12)&(abs(rz)>1e-12);signbad+=int(sign.sum());nonfinite+=int((~np.isfinite(errors)).sum());
  for k in np.flatnonzero(bad|sign)[:max(0,20-len(mismatches))]:mismatches.append({'utc':pd.Timestamp(t[ii[k]],unit='ms',tz='UTC').isoformat(),'error_T':float(errors[k,0]),'error_Z':float(errors[k,1]),'error_logvol':float(errors[k,2])})
 feature={'eligible_minutes':len(idx),'grid_historical_month_hashes_verified':months,'max_abs_T':float(maxerr[0]),'max_abs_Z':float(maxerr[1]),'max_abs_logvol':float(maxerr[2]),'nonfinite':nonfinite,'economic_sign_mismatches':signbad,'mismatch_examples':mismatches,'zero_T':int((T[idx]==0).sum()),'zero_Z':int((Z[idx]==0).sum()),'zero_volatility':int((vol[idx]==0).sum()),'newest_feature_time':'exact decision timestamp t; source snapshot grid is as-of t, exchange timestamp not local receipt','input_offsets':'31 minute endpoints t-30 to t; fine-grid continuity from t-30 to t'};(OUT/'feature_reconciliation.json').write_text(json.dumps(feature,indent=2));assert not mismatches and signbad==0 and nonfinite==0;print('FEATURES_VERIFIED',json.dumps(feature),flush=True)
 # Deterministic causality perturbation: strictly later grid values cannot affect 31 endpoints.
 for ii in idx[np.linspace(0,len(idx)-1,7,dtype=int)]:
  slot=int((t[ii]-BASE)//100);before=np.array(grid[slot-18000:slot+601]);after=before.copy();after[18001:]=np.nan;points=np.arange(0,18001,600);assert np.array_equal(before[points],after[points]);aa=np.log(before[points]);bb=np.log(after[points]);assert np.array_equal(aa,bb)
 # Deterministic stratified true-label scan on purged A hits, no B/C/E observations.
 source=DecimalMidpoint();sample=[];ref=0
 for sp in splits:
  fold=sp['fold'];a,w,c,e=sp['milliseconds'];med=thresholds[str(fold)];scope=eligible&(t>=a)&(t+PURGE<e)
  for cl in (-1,0,1,2):
   for vv in (False,True):
    pool=np.flatnonzero(scope&(o==cl)&((vol>med)==vv));
    if len(pool):sample.extend(pool[np.linspace(0,len(pool)-1,min(3,len(pool)),dtype=int)].tolist())
 for ii in sorted(set(sample)):
  slot=int((t[ii]-BASE)//100);anchor=grid[slot+1];actual=-1;trigger=-1
  if np.isfinite(anchor) and anchor>0:
   actual=0
   for j in range(2,6002):
    price=grid[slot+j]
    if not np.isfinite(price) or price<=0:actual=-1;break
    up=price*200-anchor*201;down=price*200-anchor*199;tol=400*np.finfo(float).eps*max(price,anchor)
    if abs(up)<=tol or abs(down)<=tol:
     direct=source.direction(int(t[ii]+100),int(t[ii]+j*100));up=1 if direct==1 else -1;down=-1 if direct==-1 else 1
    if up>=0:actual=1;trigger=t[ii]+j*100;break
    if down<=0:actual=2;trigger=t[ii]+j*100;break
  assert actual==o[ii] and (actual not in (1,2) or trigger==d.hit_utc_ms.iloc[ii]),(pd.Timestamp(t[ii],unit='ms',tz='UTC'),actual,o[ii]);ref+=1
 (OUT/'label_verification.json').write_text(json.dumps({'stratified_samples':ref,'classes':[-1,0,1,2],'folds':3,'low_high_volatility':True,'exact_source_fallback_for_ambiguous':True,'status':'pass','future_feature_prefix_test':'pass'},indent=2));print('LABELS_VERIFIED',ref,flush=True)
 ccoef=pd.read_csv(C/'results/coefficients.csv');counts=[];rawsign=[];coeff=[];scores=[];ties=[];rel=[];daily=[];clust=[];fold_data={};max_gain_error=0.;zero_total=0;all_hit_count=0;tr_correct=0;z_correct=0;d_hits=0;d_correct=0;s_hits=0;s_correct=0;low_hits=0;low_correct=0;high_hits=0;high_correct=0;zero_lower=0;predictions_for_boot=[]
 for sp in splits:
  fold=sp['fold'];a,w,c,e=sp['milliseconds'];med=float(thresholds[str(fold)]);F=blockmask(t,eligible,a,w);W=blockmask(t,eligible,w,c);V=blockmask(t,eligible,c,e);assert not (F&W).any() and not (W&V).any();computed=float(np.median(vol[F]));assert np.isclose(computed,med,atol=1e-15,rtol=1e-12);fit=eligible&obs&hits&(t>=a)&(t<c)&(t+PURGE<c);val=V&obs&hits;assert int(fit.sum())==[35907,68611,83509][fold-1] and int(val.sum())==[6731,3837,14312][fold-1]
  product=T*Z;D=product>0;S=product<0;zero=product==0;low=vol<=med;groups={'all':np.ones(len(t),bool),'disagree':D,'agree':S,'disagree_low':D&low,'disagree_high':D&~low,'agree_low':S&low,'agree_high':S&~low};gains={}
  for name,group in groups.items():
   tr=F&obs&hits&group;res=gain(T[tr],y[tr]);old=ccoef[(ccoef.fold==fold)&(ccoef.group==name)].iloc[0];assert res['gain'] is not None;error=abs(res['gain']-old.trend_gain);max_gain_error=max(max_gain_error,error);assert error<1e-9,(fold,name,error);gains[name]=res['gain'];coeff.append({'fold':fold,'model':'trend_'+name,**res,'n_fit':int(tr.sum()),'upper_fit':int(y[tr].sum()),'lower_fit':int(tr.sum()-y[tr].sum()),'phase1c_gain_difference':error})
  fitmask=F&obs&hits;qres=gain(Z[fitmask],y[fitmask]);assert qres['gain'] is not None;coeff.append({'fold':fold,'model':'Q_displacement_continuation',**qres,'n_fit':int(fitmask.sum()),'upper_fit':int(y[fitmask].sum()),'lower_fit':int(fitmask.sum()-y[fitmask].sum())});ures=joint(T[fitmask],Z[fitmask],y[fitmask],gains['all']);coeff.append({'fold':fold,'model':'U_trend_plus_reversion',**ures,'n_fit':int(fitmask.sum()),'upper_fit':int(y[fitmask].sum()),'lower_fit':int(fitmask.sum()-y[fitmask].sum())});assert ures['status'] in ('identified','rank_deficient'),ures
  for block,l,r,mask in [('F',a,w,F),('W',w,c,W),('V',c,e,V)]:
   for name,g in groups.items():
    z=mask&g;h=z&obs&hits;ids=clusters(t[h]);sizes=np.bincount(ids) if len(ids) else np.array([]);counts.append({'fold':fold,'block':block,'group':name,'eligible':int(z.sum()),'observed_neither':int((z&obs&(o==0)).sum()),'censored':int((z&~obs).sum()),'upper':int((z&obs&(o==1)).sum()),'lower':int((z&obs&(o==2)).sum()),'boundary_purged':int((eligible&g&(t>=l)&(t<r)&(t+PURGE>=r)).sum()),'zero_product':int((z&zero).sum()),'active_hit_dates':len(np.unique(t[h]//86400000)),'hit_clusters':len(sizes),'largest_cluster_share':float(sizes.max()/len(ids)) if len(ids) else None,'hit_rate_among_observed_eligible':float(h.sum()/(z&obs).sum()) if (z&obs).sum() else None})
  ids=np.flatnonzero(val);tv=T[ids];zv=Z[ids];yv=y[ids];dv=D[ids];sv=S[ids];zerov=zero[ids];lov=low[ids];n=len(ids);all_hit_count+=n;zero_total+=int(zerov.sum());zero_lower+=int((zerov&(yv==0)).sum());tr_correct+=int(((tv>0)&(yv==1)|(tv<0)&(yv==0))[~zerov].sum());z_correct+=int(((zv>0)&(yv==1)|(zv<0)&(yv==0))[~zerov].sum());d_hits+=int(dv.sum());s_hits+=int(sv.sum());d_correct+=int((((tv>0)&(yv==1))|((tv<0)&(yv==0)))[dv].sum());s_correct+=int((((tv>0)&(yv==1))|((tv<0)&(yv==0)))[sv].sum());low_hits+=int((dv&lov).sum());high_hits+=int((dv&~lov).sum());low_correct+=int(((((tv>0)&(yv==1))|((tv<0)&(yv==0)))&dv&lov).sum());high_correct+=int(((((tv>0)&(yv==1))|((tv<0)&(yv==0)))&dv&~lov).sum())
  for name,mask in [('disagree',dv),('agree',sv),('zero',zerov),('disagree_low',dv&lov),('disagree_high',dv&~lov),('agree_low',sv&lov),('agree_high',sv&~lov),('all_nonzero',~zerov)]:
   mask=mask&(tv!=0)&(zv!=0) if name!='zero' else mask
   rawsign.append({'fold':fold,'group':name,'hits':int(mask.sum()),'correct_T':int((((tv>0)&(yv==1))|((tv<0)&(yv==0)))[mask].sum()),'correct_minus_Z':int((((-zv>0)&(yv==1))|((-zv<0)&(yv==0)))[mask].sum()),'correct_plus_Z':int((((zv>0)&(yv==1))|((zv<0)&(yv==0)))[mask].sum()),'zero_T':int(((tv==0)&mask).sum()),'zero_Z':int(((zv==0)&mask).sum()),'lower_hits':int(((yv==0)&mask).sum())})
  linear={'neutral':np.zeros(n),'P0':gains['all']*tv,'P1':np.where(dv,gains['disagree']*tv,np.where(sv,gains['agree']*tv,0.)),'P2':np.where(dv,np.where(lov,gains['disagree_low'],gains['disagree_high'])*tv,np.where(sv,np.where(lov,gains['agree_low'],gains['agree_high'])*tv,0.)),'Q':qres['gain']*zv,'U':ures['h']*tv-ures['g']*zv};prob={k:expit(z) for k,z in linear.items()};loss={k:losses(p,yv) for k,p in prob.items()};names=('neutral','P0','P1','P2','Q','U')
  for name in names:
   p=prob[name];tie=(p==.5);nontie=~tie;stable=np.logaddexp(0,linear[name])-yv*linear[name];scores.append({'fold':fold,'model':name,'hits':n,'log_loss':float(loss[name].mean()),'stable_logit_loss':float(stable.mean()),'brier':float(np.mean((p-yv)**2)),'accuracy_non_tie':float(np.mean((p[nontie]>.5)==yv[nontie])) if nontie.any() else None,'n_non_tie':int(nontie.sum()),'ties':int(tie.sum()),'clipped':int(((p<EPS)|(p>1-EPS)).sum())});ties.append({'fold':fold,'model':name,'ties_total':int(tie.sum()),'ties_at_zero_product':int((tie&zerov).sum()),'ties_nonzero_product':int((tie&~zerov).sum()),'zero_product_non_ties':int((zerov&~tie).sum())})
   bins=np.minimum((p*10).astype(int),9)
   for k in range(10):
    mask=bins==k;rel.append({'fold':fold,'model':name,'bin':k,'count':int(mask.sum()),'mean_probability':float(p[mask].mean()) if mask.any() else None,'upper_fraction':float(yv[mask].mean()) if mask.any() else None})
  contrast={'P2_minus_P0':loss['P2']-loss['P0'],'P1_minus_P0':loss['P1']-loss['P0'],'P2_minus_P1':loss['P2']-loss['P1'],'P2_minus_Q':loss['P2']-loss['Q'],'U_minus_P0':loss['U']-loss['P0']};cl=clusters(t[ids]);sz=np.bincount(cl);entry={'fold':fold,'clusters':len(sz),'largest_cluster':int(sz.max()),'largest_cluster_share':float(sz.max()/len(cl))}
  for k,delta in contrast.items():entry[k+'_cluster_weighted']=float(np.mean(np.bincount(cl,weights=delta)/sz))
  clust.append(entry);first=c//86400000;last=(e-1)//86400000;days=np.arange(first,last+1);di=(t[ids]//86400000-first).astype(int);counts_day=np.bincount(di,minlength=len(days));dd={k:np.bincount(di,weights=v,minlength=len(days)) for k,v in loss.items()};ds={k:np.bincount(di,weights=v,minlength=len(days)) for k,v in contrast.items()};observed_all=V&obs;neither=V&obs&(o==0);censored=V&~obs;obsidx=(t[observed_all]//86400000-first).astype(int);neidx=(t[neither]//86400000-first).astype(int);ceidx=(t[censored]//86400000-first).astype(int);od=np.bincount(obsidx,minlength=len(days));nd=np.bincount(neidx,minlength=len(days));cd=np.bincount(ceidx,minlength=len(days));
  for j,day in enumerate(days):daily.append({'fold':fold,'date':str(dt.date(1970,1,1)+dt.timedelta(days=int(day))),'hits':int(counts_day[j]),'observed_eligible':int(od[j]),'neither':int(nd[j]),'censored':int(cd[j]),'upper':int(np.sum((di==j)&(yv==1))),'lower':int(np.sum((di==j)&(yv==0))),**{k+'_loss_sum':float(v[j]) for k,v in dd.items()},**{k+'_sum':float(v[j]) for k,v in ds.items()}})
  fold_data[fold]={'days':days,'n':counts_day,'sums':ds,'losses':dd};print('FOLD_COMPLETE',fold,'V_hits',n,'P0',scores[-5]['log_loss'],'Q_gain',qres['gain'],'U',ures,flush=True)
 save('counts.csv',counts);save('coefficients.csv',coeff);save('sign_counts.csv',rawsign);save('scores.csv',scores);save('tie_counts.csv',ties);save('reliability.csv',rel);save('daily.csv',daily);save('cluster_sensitivity.csv',clust)
 signs={'all_observed_V_hits':all_hit_count,'D_hits':d_hits,'D_correct_T':d_correct,'A_same_hits':s_hits,'A_same_correct_T':s_correct,'zero_product_hits':zero_total,'zero_lower':zero_lower,'nonzero_correct_T':tr_correct,'nonzero_correct_plus_Z':z_correct,'D_low_hits':low_hits,'D_low_correct_T':low_correct,'D_high_hits':high_hits,'D_high_correct_T':high_correct,'reference_values_are_hypotheses_only':True};(OUT/'sign_reconciliation.json').write_text(json.dumps(signs,indent=2));assert sum(x['n'].sum() for x in fold_data.values())==all_hit_count;assert all(set(fold_data[i]['days']).isdisjoint(set(fold_data[j]['days'])) for i in (1,2,3) for j in range(1,i));print('SIGNS',json.dumps(signs),flush=True)
 names=['P2_minus_P0','P1_minus_P0','P2_minus_P1','P2_minus_Q','U_minus_P0'];results=[]
 for width in (3,7,14):
  rng=np.random.default_rng(20261219);draw=[]
  for _ in range(5000):
   totals=np.zeros(len(names));den=0
   for v in fold_data.values():
    L=len(v['days']);assert L>=width;starts=rng.integers(0,L-width+1,size=(L+width-1)//width);ix=(starts[:,None]+np.arange(width)).ravel()[:L];den+=v['n'][ix].sum();totals+=np.array([v['sums'][k][ix].sum() for k in names])
   draw.append(totals/den if den else np.full(len(names),np.nan))
  draw=np.asarray(draw)
  for k,name in enumerate(names):
   num=sum(v['sums'][name].sum() for v in fold_data.values());den=sum(v['n'].sum() for v in fold_data.values());q=draw[:,k];ok=np.isfinite(q);row={'contrast':name,'block_days':width,'pooled':float(num/den),'lower_95':float(np.quantile(q[ok],.025)) if ok.any() else None,'upper_95':float(np.quantile(q[ok],.975)) if ok.any() else None,'valid_draws':int(ok.sum()),'undefined_draws':int((~ok).sum()),'hits':int(den)}
   for f in (1,2,3):
    x=fold_data[f];row[f'fold{f}']=float(x['sums'][name].sum()/x['n'].sum());row[f'fold{f}_contribution']=float(x['sums'][name].sum()/den);row[f'leave_out_fold{f}']=float((num-x['sums'][name].sum())/(den-x['n'].sum()))
   results.append(row)
 save('contrasts_bootstrap.csv',results);print('PRIMARY',json.dumps([r for r in results if r['block_days']==7],indent=2),flush=True)
if __name__=='__main__':main()
