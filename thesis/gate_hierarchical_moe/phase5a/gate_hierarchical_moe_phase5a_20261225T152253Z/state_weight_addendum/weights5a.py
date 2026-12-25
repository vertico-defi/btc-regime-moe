"""Post-lock state-weighted gate allocation to preselected experts."""
import json,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import numpy as np
import annual_lock5a,core5a,diagnostics5a,hmmfit5a
from keys5a import Key
from worker5a import Context

def weighted_mean(q,w,mask):
 q=np.asarray(q);w=np.asarray(w);mask=np.asarray(mask)
 if q.ndim!=1 or w.shape!=q.shape or mask.shape!=q.shape or mask.dtype!=np.bool_ or not np.isfinite(q).all() or not np.isfinite(w).all() or np.any(q<0) or np.any((w<0)|(w>1)):raise ValueError('invalid posterior-weighted gate input')
 mass=float(q[mask].sum())
 return (float(np.dot(q[mask],w[mask])/mass) if mass else None),mass

def main():
 ctx=Context();core=core5a.Core(ROOT,ctx.guard);design=core.design();lock=annual_lock5a.verify(ROOT,design,ctx.guard)
 records={r['key']:r for r in json.loads((ROOT/annual_lock5a.REL).read_text())['records']}
 report=json.loads((ROOT/'REPORT_VERIFIED.json').read_text());bp=ROOT/'review/tables/expert_banks.json'
 if report['files'].get('tables/expert_banks.json')!=hmmfit5a.sha(bp):raise ValueError('expert diagnostic table changed')
 banks=json.loads(bp.read_text());by={(b['fold'],b['upstream_seed']):b for b in banks}
 if len(by)!=9:raise ValueError('unique-bank inventory')
 reader=diagnostics5a.Diagnostics(core);rows=[]
 for f in (1,2,3):
  _,qt,q=core.posterior(f)
  E={e:core.parent.evaluation(core.prior_key(f,e,e,'X1','A')) for e in (42,43,44)};reference=E[42].t
  if any(not np.array_equal(v.t,reference) for v in E.values()):raise ValueError('fold clocks differ')
  end=int(datetime(2023+f,1,1,tzinfo=timezone.utc).timestamp()*1000);lo=int(datetime(2022+f,1,1,tzinfo=timezone.utc).timestamp()*1000)
  core.parent._label_unchanged();labels=core.parent.labels(reference,lo,end,end);core.parent._label_unchanged();ts=labels['timestamp'];pos=np.searchsorted(reference,ts)
  if not np.array_equal(ts,reference[reference+600200<end]) or not np.array_equal(reference[pos],ts):raise ValueError('label clock mismatch')
  qi=np.searchsorted(qt,ts)
  if np.any(qi>=len(qt)) or not np.array_equal(qt[qi],ts):raise ValueError('posterior join mismatch')
  hit=labels['observed'] & np.isin(labels['outcome'],[1,2]);common=np.ones(len(ts),bool)
  for item in E.values():common &= item.b[pos]>=.20
  for e in (42,43,44):
   slices={'all':hit,'own_p20':hit&(E[e].b[pos]>=.20),'all_upstream_p20':hit&common}
   states={(r['screen'],r['state']):r for r in by[(f,e)]['states']}
   if len(states)!=18:raise ValueError('state diagnostic inventory')
   for g in (42,43,44):
    for condition in ('X1','X1H'):
     for arm in ('A','N'):
      core._guard();weights,_,_=reader._inputs(Key(f,e,g,condition,arm),E[e],records);ww=weights[pos]
      for screen,mask in slices.items():
       for state in range(6):
        prior=states[(screen,state)];chosen=prior['preselected_expert'];qk=q[qi,state]
        if chosen is None:
         mass=float(qk[mask].sum());wm=None
        else:
         if chosen not in (1,2,3,4):raise ValueError('invalid preselected expert')
         wm,mass=weighted_mean(qk,ww[:,chosen-1],mask)
        if abs(mass-prior['mass'])>1e-8*max(1.,mass):raise ValueError('state mass differs from verified diagnostics')
        rows.append({'fold':f,'upstream_seed':e,'gate_seed':g,'condition':condition,'arm':arm,'screen':screen,'state':state,
          'B_validation_supported':prior['B_validation_supported'],'E_supported':prior['supported'],'preselected_expert':chosen,
          'posterior_mass':mass,'preselected_mean_gate_weight':wm,'weight_minus_equal':None if wm is None else wm-.25,
          'E_preselected_minus_equal_log_loss':prior['preselected_minus_equal'],'winner_stable':prior['winner_stable']})
   print(json.dumps({'fold':f,'upstream_seed':e,'rows':len(rows)}),flush=True)
 if len(rows)!=1944:raise ValueError('state-weighted inventory mismatch')
 value={'schema':'phase5a-state-weight-addendum-v1','design_sha256':design,'annual_lock_sha256':lock['sha256'],'source_banks_sha256':hmmfit5a.sha(bp),'rows':rows,
        'interpretation':'Descriptive posterior-weighted gate allocation on observed E hits. State IDs are fold-specific; repeated seed-pair histories are not independent. Negative preselected-minus-equal log loss favors the preselected expert. No model or trade selection is performed.'}
 out=ROOT/'weight_addendum/state_weights.json';hmmfit5a._write_once(out,(json.dumps(value,sort_keys=True,allow_nan=False,indent=2)+'\n').encode());rec={'status':'pass_state_weight_addendum','design_sha256':design,'annual_lock_sha256':lock['sha256'],'source_banks_sha256':hmmfit5a.sha(bp),'rows':len(rows),'output_sha256':hmmfit5a.sha(out),'scope':'aggregate state-weighted gate diagnostics; no individual records'}
 hmmfit5a._write_once(ROOT/'weight_addendum/VERIFIED.json',(json.dumps(rec,sort_keys=True)+'\n').encode());print(json.dumps(rec,sort_keys=True),flush=True)
if __name__=='__main__':main()
