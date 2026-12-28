"""Candidate five-policy production cohort journal; no launcher is included."""
import hashlib,json
from production_journal import Journal,encode

def account_id(cohort,policy):return json.dumps([cohort,policy],ensure_ascii=True,separators=(',',':'))
def flatten(state):
 out={'kind':'cohort_v1','timestamp_ms':state['timestamp_ms'],'missed':state['missed'],'decisions':state['decisions'],'faulted':state['faulted'],'pending_cohorts':state['pending'],'cohort_index':{},'accounts':{}}
 for cid,c in state['cohorts'].items():
  out['cohort_index'][cid]={'roster':list(c['roster']),'t0':c['t0']}
  for key,account in c['accounts'].items():
   ident=account_id(cid,key)
   if ident in out['accounts']:raise ValueError('duplicate account identity')
   out['accounts'][ident]=account
 return out
def expand(state):
 if state.get('kind')!='cohort_v1':raise ValueError('incompatible cohort journal checkpoint')
 cohorts={};used=set()
 for cid,c in state['cohort_index'].items():
  accounts={}
  for key in c['roster']:
   ident=account_id(cid,key)
   if ident in used or ident not in state['accounts']:raise ValueError('invalid persisted cohort index')
   used.add(ident);accounts[key]=state['accounts'][ident]
  cohorts[cid]={'roster':list(c['roster']),'t0':c['t0'],'accounts':accounts}
 if used!=set(state['accounts']):raise ValueError('orphaned account checkpoint')
 return {'timestamp_ms':state['timestamp_ms'],'missed':state['missed'],'decisions':state['decisions'],'faulted':state['faulted'],'pending':state['pending_cohorts'],'cohorts':cohorts}

class CohortJournal(Journal):
 def __init__(self,folder,signature,scope):
  super().__init__(folder,signature,scope)
  try:
   self.db.execute('CREATE TABLE IF NOT EXISTS cohort_plans(id TEXT PRIMARY KEY,digest TEXT NOT NULL,payload BLOB NOT NULL)');self.db.commit();self.restored_cohorts=None if self.restored is None else expand(self.restored)
  except BaseException:self.close();raise
 def record_cohort(self,t,quote,action,events,state,flush=False):
  encoded=[]
  for event in events:
   item=dict(event);cid=item['cohort'];policy=item['account'];item['policy']=policy;item['account']=account_id(cid,policy);encoded.append(item)
  super().record(t,quote,action,encoded,None if state is None else flatten(state),flush)
 def flush_cohort(self,state):super().flush(flatten(state))
 def record_arm(self,state,plan):
  if plan.get('cohort_id')!='five' or tuple(plan.get('roster',()))!=('VOL','NET','FIX','GATE','REG'):raise ValueError('production cohort must contain exactly the fixed five policies')
  if self.db.in_transaction:raise ValueError('flush the current clock before arming a cohort')
  if set(plan)!={'cohort_id','roster','recipe_sha256','verification_sha256','initial_wealth'} or type(plan['initial_wealth']) not in (int,float) or plan['initial_wealth']!=10000 or any(not isinstance(plan[k],str) or len(plan[k])!=64 or any(c not in '0123456789abcdef' for c in plan[k]) for k in ('recipe_sha256','verification_sha256')):raise ValueError('invalid cohort plan')
  cid=plan['cohort_id'];previous={'timestamp_ms':None,'missed':0,'decisions':0,'faulted':False,'pending':{},'cohorts':{}} if self.restored is None else expand(self.restored)
  raw=self.get('checkpoint')
  if raw is not None:
   import zlib
   previous=expand(json.loads(zlib.decompress(raw)))
  if state['timestamp_ms']!=self.last or state['pending'].get(cid)!=plan['roster'] or cid in previous['pending'] or cid in previous['cohorts']:raise ValueError('cohort arm mismatch')
  expected=dict(previous);expected['pending']={**previous['pending'],cid:list(plan['roster'])}
  if state!=expected:raise ValueError('arming would change an existing cohort')
  payload=encode(plan);self.db.execute('INSERT INTO cohort_plans VALUES (?,?,?)',(cid,hashlib.sha256(payload).hexdigest(),payload));super().flush(flatten(state));self.restored=flatten(state);self.restored_cohorts=state
