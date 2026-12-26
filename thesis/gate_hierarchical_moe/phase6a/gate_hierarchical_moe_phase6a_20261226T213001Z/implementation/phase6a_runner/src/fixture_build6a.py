"""Build a small, isolated synthetic predecessor with real replay artifacts."""
import hashlib,json,os
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import chronology6a,core6a,fixture_parent6a,replay6a,scope6a,signals6a,store6a
from registry6a import Key
ROOT=Path(__file__).resolve().parents[2];B=scope6a.parent5b(ROOT);H=scope6a.parent5a(ROOT)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save_npz(path,**arrays):
 path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 if path.exists():raise ValueError('synthetic input already exists')
 with path.open('xb') as f:np.savez_compressed(f,**arrays);f.flush();os.fsync(f.fileno())
def save_json(path,v):store6a.put_once(path,store6a.encode(v))
def build(guard):
 if not scope6a.fixture(ROOT) or guard() is not True:raise ValueError('guarded synthetic fixture required')
 all_t=[];all_q=[];monthly={};period=7200000
 for year in range(2022,2026):
  for month in range(1,13):
   if guard() is not True:raise RuntimeError('lost resource guard')
   lo=chronology6a.utc(year,month,1);hi=chronology6a.utc(year+1,1,1) if month==12 else chronology6a.utc(year,month+1,1);t=np.arange(lo,hi,period,dtype=np.int64);index=(t-chronology6a.utc(2022,1,1))//period;state=((t//86400000)%3).astype(int);q=np.full((len(t),6),.025);q[np.arange(len(t)),state]=.65;q[np.arange(len(t)),(state+1)%3]=.25
   signals={}
   for fold in (1,2,3):
    S=np.empty((len(t),6))
    for j in range(6):S[:,j]=1.25*np.sin(index*.17+j*.71+fold*.13)
    S[np.abs(S)<.08]=0.;evaluation_start=chronology6a.partition(fold)['E'][0];S[(t>=evaluation_start+7*86400000)&(t<chronology6a.partition(fold)['E'][1])]=0.;signals[f'signal_fold{fold}']=S
   key=f'{year:04d}-{month:02d}';path=B/'features'/f'{key}.npz';save_npz(path,timestamp=t,**signals);save_json(B/'receipts/features'/f'{key}.json',{'status':'verified','output_sha256':sha(path),'scope':'synthetic_only'});all_t.append(t);all_q.append(q);monthly[key]=sha(path)
 t=np.concatenate(all_t);q=np.concatenate(all_q);evaluation_rows={};training_counts={};scales_records=[]
 for fold in (1,2,3):
  end=chronology6a.partition(fold)['E'][1];n=int(np.searchsorted(t,end));hp=H/'hmm'/f'fold{fold}'/'filtered.npz';save_npz(hp,timestamp=t[:n],q=q[:n]);params=hp.parent/'selected.npz';save_npz(params,mu=np.zeros((6,2)),var=np.ones((6,2)),mean=np.zeros(2),std=np.ones(2));save_json(hp.parent/'SELECTED.json',{'status':'synthetic_only','parameters_sha256':sha(params)});save_json(hp.parent/'FILTERED.json',{'status':'synthetic_only','arrays_sha256':sha(hp),'model_sha256':sha(hp.parent/'SELECTED.json')});before=t<chronology6a.partition(fold)['E'][0];tt=t[before];ss=[]
  for year in range(2022,2022+fold):
   for month in range(1,13):
    with np.load(B/'features'/f'{year:04d}-{month:02d}.npz',allow_pickle=False) as z:ss.append(z[f'signal_fold{fold}'])
  S=np.concatenate(ss);co=chronology6a.cohorts(tt,fold);outcome=np.where(S[:,0]>=0,1,2).astype(np.int8);observed=np.ones(len(tt),dtype=bool);mask=tt+600200<chronology6a.partition(fold)['E'][0];tt=tt[mask];outcome=outcome[mask];observed=observed[mask];S=S[mask];co=chronology6a.cohorts(tt,fold);lp=B/'labels'/f'fold{fold}.npz';save_npz(lp,timestamp=tt,observed=observed,outcome=outcome,**{name:co[name] for name in ('A_fit','A_validation','B_fit','B_validation','C')});save_json(B/'receipts'/f'training_labels_fold{fold}.json',{'status':'pass_pre_evaluation_label_join','output_sha256':sha(lp),'E_outcomes_accessed':False,'scope':'synthetic_only'});hit=observed&np.isin(outcome,[1,2]);scale,count=signals6a.scales(S,co['A_fit']&hit)
  for j in range(6):scales_records.append({'fold':fold,'expert':j+1,'scale':float(scale[j]),'active_hits':int(count[j]),'scope':'synthetic_only'})
  training_counts[str(fold)]={'W':int(np.count_nonzero(co['W']&hit)),'C':int(np.count_nonzero(co['C']&hit))};evaluation_rows[str(fold)]=int(np.count_nonzero((t>=chronology6a.partition(fold)['E'][0])&(t<end)))
 save_json(ROOT/'receipts/ORIGINAL_SCALES.json',{'status':'pass_original_signal_scales','records':scales_records,'scope':'synthetic_only'});save_json(ROOT/'FIXTURE_CALENDAR.json',{'scope':'synthetic_only','evaluation_rows':evaluation_rows});parent=fixture_parent6a.Parent(ROOT,guard);account=parent.simulator();records=[]
 for fold in (1,2,3):
  lo,end=chronology6a.partition(fold)['E'];times=[];signal=[]
  for month in range(1,13):
   with np.load(B/'features'/f'{2022+fold:04d}-{month:02d}.npz',allow_pickle=False) as z:times.append(z['timestamp']);signal.append(z[f'signal_fold{fold}'])
  ts=np.concatenate(times);S=np.concatenate(signal);heads=core6a.sigmoid(S);f6=np.mean(heads,axis=1);pol=np.zeros((len(ts),12),dtype=np.float64);pol[:,:6]=heads;pol[:,8]=f6;mask=ts+600200<end;yy=np.where(S[mask,0]>=0,1,2).astype(np.int8);observed=np.ones(len(yy),bool);yp=ROOT/'synthetic_labels'/f'fold{fold}.npz';save_npz(yp,timestamp=ts[mask],observed=observed,outcome=yy);save_json(yp.with_suffix('.json'),{'scope':'synthetic_only','sha256':sha(yp)});grid,identity,month_hashes,exact,simulator=parent.market(fold)
  for seed in (42,43,44):
   if guard() is not True:raise RuntimeError('lost resource guard')
   key=f'fold{fold}_e{seed}';up=ROOT/'synthetic_upstream'/key/'COMMIT.json';save_json(up,{'scope':'synthetic_only','key':key});b=np.where((np.arange(len(ts))+seed)%5==0,.1,.3).astype(np.float64);binding={'scope':'synthetic_only','parent_forecast_commit_sha256':sha(up)};folder=B/'forecasts'/key;store6a.commit_arrays(folder,'evaluation_forecast',key,binding,{'timestamp':ts,'signals':S,'experts':heads,'policies':pol,'breakout':b});out=replay6a.replay(Key(fold,seed,'G'),ts,b,np.ascontiguousarray(f6),grid,exact,simulator)
   if set(out)==set(replay6a.FIELDS)|{'terminal'}:out={k:out[k] for k in replay6a.FIELDS}
   accountkey=key+'_F6_p20';store6a.commit_arrays(B/'accounts'/accountkey,'annual_account',accountkey,{'scope':'synthetic_only','key':accountkey},out,compress=True);records.append({'key':accountkey,'commit_sha256':sha(B/'accounts'/accountkey/'COMMIT.json')});print(json.dumps({'stage':'synthetic_parent_F6','fold':fold,'seed':seed}),flush=True)
  grid=None;parent.grid_cache=None
 result={'status':'pass_synthetic_fixture_inputs','scope':'synthetic_only','monthly_count':48,'evaluation_rows':evaluation_rows,'training_counts':training_counts,'parent_accounts':records,'note':'Synthetic times, signals, labels and constant prices; no real market observations.'};save_json(ROOT/'receipts/FIXTURE_INPUTS.json',result);return result
