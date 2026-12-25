"""Integrated real-data Phase 4A model/replay pilot, gated by frozen design."""
import hashlib,json,os,time
import numpy as np
from inputs4a import ROOT
from feature_stage4a import sha,atomic
from training4a import design
from inference4a import KEYS
from grid4a import Grid
from decimal4a import DecimalMidpoint
from replay4a import account,calls
from model_inputs4a import inputs
from forecasts4a import routed
from replay_stage4a import prior_control,cutoff

DAY=86400000

def digest_arrays(out):
 h=hashlib.sha256()
 for name in ('calls','orders','trades','daily','extrema','equity','position','pending','scheduled'):
  x=np.ascontiguousarray(out[name]);h.update(name.encode());h.update(str(x.dtype).encode());h.update(json.dumps(x.shape).encode());h.update(memoryview(x).cast('B'))
 return h.hexdigest()

def run(banks,gates):
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('integrated pilot requires guard')
 _,dh=design();folder=ROOT/'forecasts/fold1_seed42';marker=json.loads((folder/'COMMIT.json').read_text());source=folder/'E.npz'
 if marker.get('status')!='pass' or marker['spec']['design_sha256']!=dh or sha(source)!=marker['E_sha256'] or marker['E_labels_accessed'] is not False:raise ValueError('pilot forecast prerequisite')
 if marker.get('fixed_alias')!={'X2|F':'X1|F'}:raise ValueError('missing fixed forecast alias')
 lo=1672531200000;year_end=1704067200000;native=cutoff(1,42);reader=Grid();decimal=DecimalMidpoint();start=time.monotonic()
 with np.load(source,allow_pickle=False) as z:
  all_t=z['timestamp'];all_b=z['B'];all_group=np.sum(z['P_B0']>.5,axis=1).astype('i1')
  for days in range(7,15):
   end=lo+days*DAY;ix=np.flatnonzero(all_t<end);t=all_t[ix];b=all_b[ix];group=all_group[ix];grid=reader.read(lo,end);results={}
   for key in KEYS:
    cond,arm,screen=key;p=z[f'p_{cond}_{arm}'][ix];control=prior_control(1,42,arm,screen) if cond=='X0' else None
    try:out=account(t,b,p,np.ones(len(t),dtype=bool),native,screen,lo,end,grid,decimal.direction,arm,guard_end=year_end,group=group if control else None,control=control)
    except RuntimeError as err:
     if str(err)=='unresolved_position_or_order':break
     raise
    results['|'.join(key)]={'orders':int(out['orders'].sum()),'trades':len(out['trades']),'terminal':float(out['terminal']),'daily_rows':len(out['daily']),'account_sha256':digest_arrays(out)}
   if len(results)==22:
    if not any(item['trades'] for item in results.values()):raise ValueError('pilot has no fills for independent accounting')
    # Reconstruct a deterministic sample directly from selected checkpoints and features.
    fpath=ROOT/'features/2023-01.npz';fr=json.loads((ROOT/'features/2023-01.json').read_text())
    if sha(fpath)!=fr['sha256']:raise ValueError('pilot feature identity')
    sc0=json.loads((ROOT/'models/fold1_scalers.json').read_text())['scalers']
    sc={k:{field:np.asarray(v,dtype=bool if field=='constant' else np.float64) for field,v in values.items()} for k,values in sc0.items()}
    picks=np.unique(np.r_[np.linspace(0,len(t)-1,min(32,len(t)),dtype=int),np.argsort(np.abs(z['p_X1_N'][ix]-.55))[:8],np.argsort(np.abs(z['p_X2_N'][ix]-.45))[:8]])
    with np.load(fpath,allow_pickle=False) as feature:
     ft=feature['selected_timestamp'];positions=np.searchsorted(ft,t[picks])
     if np.any(positions>=len(ft)) or not np.array_equal(ft[positions],t[picks]):raise ValueError('pilot feature sample keys')
     views=inputs(feature['X_fold1'][positions],feature['h_fold1'][positions],feature['U'][positions],feature['L'][positions],sc)
     check=routed(views,banks,gates,b[picks])
    for key in KEYS:
     cond,arm,screen=key;item=check[(cond,arm)];saved=z[f'p_{cond}_{arm}'][ix[picks]]
     if not np.allclose(item['p'],saved,rtol=0,atol=1e-12):raise ValueError('pilot sample forecast mismatch')
     if arm in ('A','N') and not np.allclose(item['weights'],z[f'w_{cond}_{arm}'][ix[picks]],rtol=0,atol=1e-12):raise ValueError('pilot sample gate mismatch')
     threshold=native if screen=='native' else .2
     expected=np.array([1 if bb>=threshold and pp>=.55 else -1 if bb>=threshold and pp<=.45 else 0 for bb,pp in zip(b[picks],saved)],dtype='i1')
     if not np.array_equal(expected,calls(t[picks],b[picks],saved,np.ones(len(picks),bool),threshold,lo,end,guard_end=year_end)):raise ValueError('pilot sampled decision mismatch')
    p1=z['p_X1_N'][ix];p2=z['p_X2_N'][ix];d=(p1>=.55).astype('i1')-(p1<=.45).astype('i1');e=(p2>=.55).astype('i1')-(p2<=.45).astype('i1');different=np.flatnonzero(d!=e)
    result={'status':'pass_model_replay_component','scope':'full-fit models, pilot prefix and independent account adapter; recovery and other checks still required','fold':1,'seed':42,'days':days,'canonical_accounts':22,'aliases':{'X2|F|native':'X1|F|native','X2|F|p20':'X1|F|p20'},'accounts':results,'first_X1_X2_direction_disagreement_ms':int(t[different[0]]) if len(different) else None,'independent_sampled_rows':len(picks),'design_sha256':dh,'forecast_sha256':marker['E_sha256'],'seconds':round(time.monotonic()-start,3)}
    atomic('pilot/model_replay_component.json',result);print(json.dumps({'phase':'model_pilot','status':result['status'],'accounts':22,'days':days}),flush=True);return result
 raise RuntimeError('no common flat pilot boundary within 14 days')
