"""Independent process replay of an isolated pilot journal, never production."""
import json,sys,zlib
from decimal import Decimal
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from dashboard_fixture import open_database
from paper_core import Engine
from reference_roster import ReferenceRoster,REFERENCE_SOURCE
from thin_path import load_candidate

def decode(value):return json.loads(zlib.decompress(value))
def packed(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)

def verify(folder,test_dependencies=None):
 folder=Path(folder).absolute();base=(ROOT/'pilot') if test_dependencies is None else (ROOT/'tmp/synthetic')
 if base not in folder.parents or folder.resolve()!=folder:raise ValueError('journal outside verification scope')
 db=open_database(folder)
 try:
  db.execute('BEGIN')
  if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('pilot journal integrity')
  saved=decode(db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone()[0]);sessions=db.execute('SELECT previous_checkpoint,first_slot FROM sessions WHERE first_slot IS NOT NULL ORDER BY first_slot').fetchall()
  boundaries={first:previous for previous,first in sessions};events={}
  for t,key,n,data in db.execute('SELECT t,account,ordinal,payload FROM events ORDER BY t,account,ordinal'):events.setdefault(t,[]).append((key,n,decode(data)))
  decisions={t:decode(data) for t,data in db.execute('SELECT t,payload FROM decisions')}
  if test_dependencies is None:
   signature=json.loads(db.execute("SELECT v FROM meta WHERE k='signature'").fetchone()[0]);roster=signature['signature']['roster'];universe={x['key'] for x in json.loads((ROOT/'MODEL_INVENTORY.json').read_text())['labels']}|set(REFERENCE_SOURCE)
   if signature.get('scope')!='pilot' or not isinstance(roster,list) or len(set(roster))!=len(roster) or not set(REFERENCE_SOURCE)<=set(roster) or not set(roster)<=universe or len(roster)<=len(REFERENCE_SOURCE):raise ValueError('invalid pilot roster')
   models=load_candidate();mean,std=models.reference.head[42][:2];models=ReferenceRoster(models)
  else:models,roster,mean,std=test_dependencies
  if set(roster)!=set(saved['accounts']):raise ValueError('journal roster mismatch')
  e=Engine(models,roster,mean,std);count=0;observed=[];last=None
  for row in db.execute('SELECT t,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size FROM ticks ORDER BY t'):
   t,exchange,receive,book_id,bid,bid_size,ask,ask_size=row
   if t in boundaries and count:
    if boundaries[t]!=last:raise ValueError('session boundary checkpoint mismatch')
    e=Engine(e.models,roster,mean,std,restored=e.snapshot())
   if count==0 and (t not in boundaries or boundaries[t] is not None):raise ValueError('missing initial session boundary')
   q=None if bid is None else {'bid':bid,'bid_size':bid_size,'ask':ask,'ask_size':ask_size,'mid':str((Decimal(bid)+Decimal(ask))/2),'exchange_ms':exchange,'receive_ms':receive,'id':book_id}
   expected=decisions.get(t)
   if expected is not None and 'error_type' in expected:raise ValueError('pilot inference fault')
   action,got=e.tick(t,q,lambda:(expected['finished_ms'] if expected else t),allow_new=expected['risk_allowed'] if expected else False)
   if packed(action)!=packed(expected):raise ValueError('pilot decision replay mismatch at '+str(t))
   indexed=[];ordinals={}
   for event in got:
    k=event['account'];n=ordinals.get(k,0);ordinals[k]=n+1;indexed.append((k,n,event))
   if packed(sorted(indexed,key=lambda x:(x[0],x[1])))!=packed(events.get(t,[])):raise ValueError('pilot account event mismatch at '+str(t))
   if action is not None and action['on_time']:observed.append(t)
   count+=1;last=t
  if packed(e.snapshot())!=packed(saved):raise ValueError('pilot final checkpoint mismatch')
  if len(observed)<3 or not any(observed[i+1]-observed[i]==60000 and observed[i+2]-observed[i+1]==60000 for i in range(len(observed)-2)):raise ValueError('pilot needs three consecutive on-time joint minutes')
  return {'status':'pilot_journal_self_replay_pass' if test_dependencies is None else 'synthetic_journal_self_replay_only','tick_count':count,'decision_count':len(decisions),'on_time_batches':len(observed),'first_on_time_ms':observed[0],'accounts':len(roster),'limitations':['Recomputes from the journal using separately instantiated adapters; independent historical formula parity and full protocol acceptance remain mandatory.','Recorded finish timestamps are replayed as inputs and are not independently authenticated by this check.']}
 finally:db.close()

if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('usage: verify_pilot_replay.py PILOT_DIRECTORY')
 print(json.dumps(verify(sys.argv[1]),sort_keys=True),flush=True)
