"""Reconcile saved original-cohort snapshots; never controls or reads a service.

This is one check in final reporting, not final report acceptance. A caller
must independently authenticate the retirement, captured files and receipt.
"""
import hashlib,json,math

ARMS=('F','A','N','S','Aj','Nj')
SEEDS=(42,43,44)
KEYS={f'{a}.{s}' for a in ARMS for s in SEEDS}

def _sha(raw):return hashlib.sha256(raw).hexdigest()
def _rows(snapshot):
 rows=snapshot.get('rows')
 if not isinstance(rows,list) or len(rows)!=18:raise ValueError('expected 18 account rows')
 result={}
 for row in rows:
  if not isinstance(row,dict) or row.get('account') in result:raise ValueError('duplicate or invalid account row')
  result[row.get('account')]=row
 if set(result)!=KEYS:raise ValueError('unexpected account roster')
 return result

def reconcile(interim_raw,final_raw,receipt_raw):
 """Return deltas only after strict identity, cutoff and event-prefix checks."""
 if not all(isinstance(x,bytes) for x in (interim_raw,final_raw,receipt_raw)):raise ValueError('raw evidence bytes required')
 interim=json.loads(interim_raw);final=json.loads(final_raw);receipt=json.loads(receipt_raw)
 if interim.get('kind')!='interim_not_final' or final.get('kind')!='final_after_retirement' or receipt.get('status')!='final_checkpoint_identity_only_not_retirement_proof':raise ValueError('incorrect evidence stage')
 binding=receipt.get('interim_binding',{})
 if binding.get('snapshot_sha256')!=_sha(interim_raw) or binding.get('cutoff_ms')!=interim.get('checkpoint',{}).get('t'):raise ValueError('interim binding differs')
 raw=final.get('checkpoint_raw')
 if not isinstance(raw,str) or _sha(raw.encode())!=receipt.get('checkpoint_sha256') or json.loads(raw)!=final.get('checkpoint'):raise ValueError('final checkpoint binding differs')
 a=interim['checkpoint'];b=final['checkpoint'];start=a.get('t');end=b.get('t')
 if type(start) is not int or type(end) is not int or end<start or end!=receipt.get('cutoff_ms'):raise ValueError('invalid cutoff chronology')
 if interim.get('signature')!=final.get('signature') or interim.get('source_code_sha256')!=final.get('source_code_sha256') or final.get('source_code_sha256')!=receipt.get('source_sha256'):raise ValueError('signature or source identity differs')
 if set(a.get('accounts',{}))!=KEYS or set(b.get('accounts',{}))!=KEYS:raise ValueError('checkpoint roster differs')
 before=_rows(interim);after=_rows(final)
 old_events=interim.get('events');new_events=final.get('events')
 if not isinstance(old_events,list) or not isinstance(new_events,list) or len(new_events)<len(old_events) or new_events[:len(old_events)]!=old_events:raise ValueError('historical event prefix differs')
 if any(not isinstance(e,list) or len(e)!=3 or type(e[0]) is not int or e[0]<=start or e[0]>end or e[1] not in KEYS for e in new_events[len(old_events):]):raise ValueError('invalid new event chronology')
 if type(a.get('missed')) is not int or type(b.get('missed')) is not int or b['missed']<a['missed']:raise ValueError('missed-slot count regressed')
 delta=[]
 for key in sorted(KEYS):
  x=before[key];y=after[key];ca=a['accounts'][key];cb=b['accounts'][key]
  if x.get('first_decision_utc')!=y.get('first_decision_utc') or ca.get('start')!=cb.get('start'):raise ValueError('account origin differs')
  item={'account':key}
  for field in ('trades','turnover'):
   v=x.get(field);w=y.get(field)
   if type(v) is not int or type(w) is not int or v<0 or w<v or ca.get(field)!=v or cb.get(field)!=w:raise ValueError('account cumulative count differs')
   item[field+'_delta']=w-v
  for field in ('cash','equity','gross_return','max_drawdown'):
   v=x.get(field);w=y.get(field)
   if type(v) not in (int,float) or type(w) not in (int,float) or not math.isfinite(v) or not math.isfinite(w):raise ValueError('invalid account metric')
   if field=='max_drawdown' and w<v:raise ValueError('maximum drawdown regressed')
   item[field+'_delta']=w-v
  if x['cash']!=ca.get('cash') or y['cash']!=cb.get('cash'):raise ValueError('row and checkpoint cash differ')
  delta.append(item)
 return {'status':'partial_snapshot_reconciliation_only','interim_cutoff_ms':start,'final_cutoff_ms':end,'accounts':18,'new_event_count':len(new_events)-len(old_events),'missed_slots_delta':b['missed']-a['missed'],'account_deltas':delta,'limitations':['Does not verify retirement or receipt authenticity.','Does not independently verify journal events or final report calculations.','Does not constitute final acceptance.']}
