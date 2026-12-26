"""Post-lock 2025 action, trade and calendar diagnostics."""
import json
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import scope5c
import freeze5c,numerics5c,parent_audit5c as auth,parent_accounts5c,production5c,store5c,trade5c
PAIRS=(('I','K6','K6N'),('M','K6N','E1'),('T','K6','E1'))
def run(root,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 design=freeze5c.verify(root);config_sha=production5c.config(root,design);lock=root/'receipts/ACCOUNT_LOCK.json';score=root/'receipts/SCORING_VERIFIED.json'
 if json.loads(lock.read_text()).get('status')!='pass_all_account_lock' or json.loads(score.read_text()).get('status')!='pass_post_lock_scoring':raise ValueError('locked scoring required')
 sf=root/'numeric/scoring';binding=json.loads((sf/'binding.json').read_text());s=store5c.verify_arrays(sf,'phase5c_scoring','scoring',binding)
 if s is None or binding.get('design_sha256')!=design:raise ValueError('scoring identity')
 _,_,wp=parent_accounts5c.unit(scope5c.parent(root)/'models/fold3/K6','allocator','fold3_K6');w=np.asarray(json.loads(wp.read_text())['weights'],dtype=np.float64)
 lo=int(datetime(2025,1,1,tzinfo=timezone.utc).timestamp()*1000);end=numerics5c.STOP;cells=[]
 for seed in (42,43,44):
  if guard() is not True:raise RuntimeError('lost resource guard')
  folder=scope5c.parent(root)/'forecasts'/f'fold3_e{seed}';_,_,p=parent_accounts5c.unit(folder,'evaluation_forecast',f'fold3_e{seed}')
  with np.load(p,allow_pickle=False) as z:t=z['timestamp'];f=z['experts'];b=z['breakout'];old=z['policies'][:,10]
  probabilities,_=numerics5c.probabilities(f,w,b,old);accounts={}
  for j,policy in enumerate(numerics5c.POLICIES):
   key=f'fold3_e{seed}_{policy}_p20'
   if policy=='K6N':
    af=root/'accounts'/key;ab=json.loads((af/'binding.json').read_text());out=store5c.verify_arrays(af,'phase5c_annual_account',key,ab)
    if out is None or ab.get('design_sha256')!=design or ab.get('config_sha256')!=config_sha:raise ValueError('new account identity')
   else:
    af=scope5c.parent(root)/'accounts'/key;_,_,ap=parent_accounts5c.unit(af,'annual_account',key)
    with np.load(ap,allow_pickle=False) as z:out={k:z[k] for k in z.files}
   if not np.array_equal(out['calls'],numerics5c.calls(t,b,probabilities[:,j],end)):raise ValueError('diagnostic calls differ')
   accounts[policy]=out
  pairs={};names={p:i for i,p in enumerate(numerics5c.POLICIES)}
  for name,left,right in PAIRS:
   a=accounts[left];c=accounts[right];pair=trade5c.compare(t,a,c);ta=a['trades'];tb=c['trades'];_,ia,ib=np.intersect1d(ta['entry'],tb['entry'],assume_unique=True,return_indices=True);same=int(np.count_nonzero(ta['side'][ia]==tb['side'][ib]));opp=len(ia)-same
   if (pair['common_same_side'],pair['simultaneous_opposite'],pair['left_only'],pair['right_only'])!=(same,opp,len(ta)-len(ia),len(tb)-len(ib)):raise ValueError('independent trade matching mismatch')
   pairs[name]=pair
  delta=probabilities[:,2]-probabilities[:,1];screen=(t+600200<end)&(b>=.2);changed=screen&(accounts['K6']['calls']!=accounts['K6N']['calls']);neutral=f[:,4]==.5
  if np.any(changed&neutral):raise ValueError('neutral E5 changed a call')
  cross={}
  for tag,sign in (('above',f[:,4]>.5),('equal',neutral),('below',f[:,4]<.5)):
   for agree,mask in (('agree',np.sign(f[:,4]-.5)==np.sign(f[:,0]-.5)),('disagree',np.sign(f[:,4]-.5)==-np.sign(f[:,0]-.5)),('either_neutral',(f[:,4]==.5)|(f[:,0]==.5))):
    eligible=changed&sign&mask
    if agree!='either_neutral':eligible &= (f[:,4]!=.5)&(f[:,0]!=.5)
    cross[tag+'_'+agree]=int(np.count_nonzero(eligible))
  summaries={}
  for policy,out in accounts.items():
   q=trade5c.summarize(t,out);tr=out['trades'];time_ms=int(np.sum(tr['exit']-tr['entry'])) if len(tr) else 0;wealth=float(out['extrema'][2]);log_components=sum(q['exit_log_wealth'].values())
   if abs(log_components-float(np.log(wealth)))>2e-10:raise ValueError('trade log wealth mismatch')
   q.update({'holding_ms':time_ms,'mean_holding_ms':time_ms/len(tr) if len(tr) else None,'exposure_fraction':time_ms/(end-lo),'long_fills':int(np.count_nonzero(tr['side']==1)),'short_fills':int(np.count_nonzero(tr['side']==-1)),'terminal_log_wealth':float(np.log(wealth))});summaries[policy]=q
  monthly=[]
  for month in range(1,13):
   start=int(datetime(2025,month,1,tzinfo=timezone.utc).timestamp()*1000);stop=int(datetime(2026,1,1,tzinfo=timezone.utc).timestamp()*1000) if month==12 else int(datetime(2025,month+1,1,tzinfo=timezone.utc).timestamp()*1000);a=(start-lo)//86400000;z=(stop-lo)//86400000;den=int(s['hit_count'][731+a:731+z,seed-42].sum());entry={'month':f'2025-{month:02}','screened_hits':den,'policies':{}}
   for j,policy in enumerate(numerics5c.POLICIES):
    tr=accounts[policy]['trades'];entry['policies'][policy]={'gross_return':float(np.prod(1+accounts[policy]['daily'][a:z])-1),'conditional_log_loss':float(s['loss_sum'][731+a:731+z,seed-42,j].sum()/den) if den else None,'fills':int(np.count_nonzero((tr['entry']>=start)&(tr['entry']<stop)))}
   monthly.append(entry)
  cell={'seed':seed,'pairs':pairs,'trade_summary':summaries,'E5_changed_call_crosstab':cross,'changed_calls':int(changed.sum()),'neutral_E5_changed_calls':int(np.count_nonzero(changed&neutral)),'screened_probability_adjustment_abs_mean':float(np.mean(np.abs(delta[screen]))) if screen.any() else None,'screened_distance_to_lower_mean':float(np.mean(np.abs(probabilities[screen,1]-.45))) if screen.any() else None,'screened_distance_to_upper_mean':float(np.mean(np.abs(probabilities[screen,1]-.55))) if screen.any() else None,'monthly':monthly};cells.append(cell)
  print(json.dumps({'stage':'diagnostics','seed':seed,'state':'verified'}),flush=True)
 binding={'design_sha256':design,'config_sha256':config_sha,'account_lock_sha256':auth.sha(lock),'scoring_receipt_sha256':auth.sha(score)};value={'status':'pass_diagnostics','cells':cells,'limits':'Trade categories and log-wealth components are descriptive and are not additive Sharpe or causal trade attribution.'};folder=root/'diagnostics/aggregate';old=store5c.verify(folder,'phase5c_diagnostics','aggregate',binding)
 if old is None:store5c.commit(folder,'phase5c_diagnostics','aggregate',binding,value);old=store5c.verify(folder,'phase5c_diagnostics','aggregate',binding)
 if old!=value:raise ValueError('diagnostic commitment mismatch')
 return value
