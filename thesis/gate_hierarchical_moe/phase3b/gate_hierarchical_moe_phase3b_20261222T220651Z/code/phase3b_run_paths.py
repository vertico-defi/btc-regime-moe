"""Bounded Phase 3B stream loading, account fingerprints and serial replays."""
import datetime,hashlib,json,os,resource,time
from pathlib import Path
import numpy as np,pandas as pd
import engine
from phase3b_registry import ARMS,FOLDS,SEEDS,TASKS
from phase3b_grid import resolver,year_grid,STOP
from phase3b_paths import run_account
from fit_core import sha
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];P1=ROOT/'experiments/gate_hierarchical_moe';P2=ROOT/'experiments/gate_hierarchical_moe_phase2_20261221T095433Z';P3A=ROOT/'experiments/gate_hierarchical_moe_phase3a_20261221T222741Z';DAY=86400000

def atomic(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n');os.replace(tmp,p)
def status(phase,**kw):
 d={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'phase':phase,'pid':os.getpid(),**kw};atomic(P/'status.json',d)
 with (P/'events.jsonl').open('a') as f:f.write(json.dumps(d,allow_nan=False)+'\n')
 print(json.dumps(d,allow_nan=False),flush=True)

def load_stream(fold,seed,arm,*,hi=None):
 if fold not in FOLDS or seed not in SEEDS or arm not in ARMS:raise ValueError('invalid replay key')
 cfg=P2/'CONFIG_FROZEN.json';head=P2/'HEAD_FIT_CONFIG.json';split=P1/'split_manifest.json'
 if sha(cfg)!='dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5' or sha(head)!=json.loads(cfg.read_text())['artifact_sha256']['HEAD_FIT_CONFIG.json']:raise ValueError('historical config mismatch')
 spec=json.loads(head.read_text())
 if sha(split)!=spec['dependencies']['split_sha256']:raise ValueError('split checksum')
 lo,end=[int(pd.Timestamp(x).timestamp()*1000) for x in json.loads(split.read_text())['folds'][fold-1]['E']];until=end if hi is None else int(hi)
 if not lo<until<=end<=STOP:raise ValueError('out-of-range replay boundary')
 tf=P1/f'runs/phase1/fold{fold}_seed{seed}/transforms.json'
 if sha(tf)!=spec['dependencies']['transform_hashes'][f'fold{fold}_seed{seed}']:raise ValueError('transform checksum')
 cutoff=float(json.loads(tf.read_text())['training_hit_prevalence']);pre=json.loads((P/'review/preflight.json').read_text());q=[r for r in pre['streams'] if (r['fold'],r['seed'])==(fold,seed)]
 if pre.get('status')!='pass' or len(q)!=1 or cutoff!=q[0]['cutoff'] or not 0<cutoff<1:raise ValueError('cutoff provenance')
 source=P/f'data/fold{fold}_seed{seed}_E.npz';marker=json.loads(source.with_name(source.stem+'_COMMIT.json').read_text())
 if not marker['fixed_control_streams_exact'] or sha(source)!=marker['sha256']:raise ValueError('E stream checksum')
 with np.load(source,allow_pickle=False) as z:
  t=z['timestamp'];n=int(np.searchsorted(t,until));t=t[:n].copy();b=z['B'][:n].copy();p=z['p_'+arm][:n].copy();group=z['group'][:n].copy()
 if not len(t) or t.dtype!=np.int64 or t[0]<lo or t[-1]>=until or not np.all(np.diff(t)>0) or not np.isin(group,range(5)).all():raise ValueError('invalid E clock or groups')
 if not np.isfinite(b).all() or not np.isfinite(p).all() or ((b<0)|(b>1)|(p<0)|(p>1)).any():raise ValueError('invalid forecast')
 return dict(timestamp=t,B=b,direction=p,group=group,cutoff=cutoff,lo=lo,hi=until,guard_end=end,stream_sha256=marker['sha256'])
def identity(cfg,key,stream,pilot):
 x={'config_sha256':cfg,'key':list(key),'stream_sha256':stream['stream_sha256'],'pilot':bool(pilot),'lo':stream['lo'],'hi':stream['hi'],'guard_end':stream['guard_end'],'cutoff':stream['cutoff']};return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def run_one(dest,key,cfg,stream,grid,exact,*,pilot,interrupt=False):
 return run_account(dest,key,identity(cfg,key,stream,pilot),pilot=pilot,lo=stream['lo'],hi=stream['hi'],guard_end=stream['guard_end'],t=stream['timestamp'],b=stream['B'],p=stream['direction'],groups=stream['group'],grid=grid,cutoff=stream['cutoff'],decimal_direction=exact,interrupt_after_trace=interrupt)
def same(a,b):
 r,t=a[:2];q,u=b[:2]
 for k in ('trades','events','daily_returns','turnover','equity','minimum_equity','maximum_equity','group_stats','cash_recovered_days'):
  if engine.clean(r[k])!=engine.clean(q[k]):raise ValueError('recovery differs: '+k)
 if set(t)!=set(u):raise ValueError('recovery trace schema')
 for k in t:
  if not np.array_equal(t[k],u[k]):raise ValueError('recovery trace differs: '+k)

def control_prefix(record,hi,arm):
 oldarm={'Ff':'F','Sf':'S','U':'U'}[arm];old=P3A/f'runs/fold1_seed42/{oldarm}';mark=engine.get(old/'COMMIT.json');ref=engine.get(old/'COMPLETE.json')
 if engine.sha(old/'COMPLETE.json')!=mark['account_sha256'] or engine.sha(old/'decision_trace.npz')!=ref['trace_sha256'] or not ref['complete'] or ref['pilot']:raise ValueError('historical account receipt mismatch')
 r,tr=record[:2];oldtr=engine.load(old/'decision_trace.npz');n=np.searchsorted(oldtr['timestamp'],hi)
 for k in ('timestamp','B','direction','position','pending','equity','scheduled','flat_opportunity','order'):
  if not np.array_equal(tr[k],oldtr[k][:n]):raise ValueError('historical prefix mismatch: '+arm+' '+k)
 trades=[x for x in ref['trades'] if x['entry_slot']<hi//100]
 if not all(x['exit_slot']<hi//100 for x in trades) or engine.clean(r['trades'])!=engine.clean(trades) or engine.clean(r['events'])!=engine.clean([x for x in ref['events'] if x[0]<hi//100]):raise ValueError('historical prefix economics mismatch: '+arm)
 prior=ref['daily_returns'][:len(r['daily_returns'])]
 for i,(a,b) in enumerate(zip(r['daily_returns'],prior)):
  if (a['day'],a['return'],a['quote_start_valid'])!=(b['day'],b['return'],b['quote_start_valid']) or (i+1<len(prior) and a['quote_end_valid']!=b['quote_end_valid']):raise ValueError('historical daily prefix mismatch: '+arm)
 if len(prior)!=len(r['daily_returns']) or abs(r['equity']-ref['utc_boundary_equity'][str(hi//DAY)])>2e-10:raise ValueError('historical cash mismatch: '+arm)
 return {'status':'pass','historical_arm':oldarm,'account_sha256':mark['account_sha256'],'days':len(prior),'fills':len(trades)}

def production(config_hash):
 pilot=json.loads((P/'review/pilot_check.json').read_text())
 if pilot.get('status')!='pass':raise ValueError('pilot required')
 exact=resolver();completed=0;durations=[];started=time.monotonic()
 for fold in FOLDS:
  first=load_stream(fold,42,'U');grid=year_grid(first['lo'],first['guard_end'])
  for seed in SEEDS:
   for arm in ARMS:
    key=(fold,seed,arm);stream=load_stream(*key);tic=time.monotonic();status('production',completed=completed,expected=81,key=list(key),stage='start');r,tr,receipt,cached=run_one(P/f'runs/fold{fold}_seed{seed}/{arm}',key,config_hash,stream,grid,exact,pilot=False);elapsed=time.monotonic()-tic
    if not cached:durations.append(elapsed)
    completed+=1;status('production',completed=completed,expected=81,key=list(key),stage='verified',elapsed_seconds=round(time.monotonic()-started,2),path_seconds=round(elapsed,2),eta_seconds=(sum(durations)/len(durations)*(81-completed) if durations else None),max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,reused=cached);del r,tr
  del grid
 keys={(f,s) for f in FOLDS for s in SEEDS}
 expected={f'runs/fold{f}_seed{s}/{a}/COMMIT.json' for f,s in keys for a in ARMS};actual={q.relative_to(P).as_posix() for q in P.glob('runs/fold*_seed*/*/COMMIT.json')}
 if completed!=81 or actual!=expected:raise ValueError('production exact key set mismatch')
 atomic(P/'review/production_complete.json',{'status':'pass','config_sha256':config_hash,'accounts':81,'exact_key_sets':'pass','elapsed_session_seconds':time.monotonic()-started});status('production_complete',completed=81,expected=81)
