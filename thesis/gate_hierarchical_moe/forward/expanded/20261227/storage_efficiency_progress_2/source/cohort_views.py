"""Read-only views of the expansion's own cohort journal, never the legacy DB."""
import json,sqlite3,time,zlib
from decimal import Decimal
from pathlib import Path
from urllib.parse import quote
from account import Account
from cohort_journal import account_id
ROOT=Path(__file__).resolve().parents[1]

def open_database(folder):
 folder=Path(folder).absolute();runtime=ROOT/'runtime';synthetic=ROOT/'tmp/synthetic'
 if folder.resolve()!=folder or not (runtime in folder.parents or synthetic in folder.parents):raise ValueError('viewer restricted to own runtime or synthetic fixtures')
 path=folder/'paper.sqlite3'
 if path.is_symlink() or not path.is_file():raise ValueError('missing or unsafe cohort database')
 db=sqlite3.connect('file:'+quote(str(path),safe='/')+'?mode=ro',uri=True,timeout=2)
 try:
  raw=db.execute("SELECT v FROM meta WHERE k='signature'").fetchone();scope=json.loads(raw[0])['scope'] if raw else None;expected='production' if runtime in folder.parents else 'synthetic'
  if scope!=expected:raise ValueError('cohort scope does not match directory')
  return db
 except BaseException:db.close();raise

def sample(db,filter_text=''):
 db.execute('BEGIN')
 try:
  signature=json.loads(db.execute("SELECT v FROM meta WHERE k='signature'").fetchone()[0]);scope=signature['scope'];raw=db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone();tick=db.execute('SELECT t,bid,ask,receive_ms FROM ticks ORDER BY t DESC LIMIT 1').fetchone()
  label='PRODUCTION PAPER VIEWER' if scope=='production' else 'SYNTHETIC COHORT VIEWER'
  if raw is None or tick is None:return {'scope':label,'status':'NO CHECKPOINT'}
  state=json.loads(zlib.decompress(raw[0]))
  if state.get('kind')!='cohort_v1' or tick[0]!=state['timestamp_ms']:raise ValueError('cohort checkpoint clock mismatch')
  mid=None if tick[1] is None or tick[2] is None else str((Decimal(tick[1])+Decimal(tick[2]))/2);rows=[]
  for ident,saved in sorted(state['accounts'].items()):
   cid,policy=json.loads(ident)
   if any(term.lower() not in (cid+' '+policy).lower() for term in filter_text.split()):continue
   view=Account.from_dict(saved).snapshot(mid);rows.append({'key':ident,'cohort':cid,'policy':policy,'position':view['position'],'equity':view['equity'],'pending':view['pending'],'trades':view['trades'],'halted':view['halted']})
  age=None if tick[3] is None else time.time_ns()//1000000-tick[3]
  cohorts={cid:{'t0':v['t0'],'accounts':len(v['roster'])} for cid,v in state['cohort_index'].items()}
  return {'scope':label,'timestamp_ms':tick[0],'quote_age_ms':age,'quote_fresh':age is not None and 0<=age<=2000,'accounts':len(state['accounts']),'matched':len(rows),'decisions':state['decisions'],'missed':state['missed'],'faulted':state['faulted'],'cohorts':cohorts,'pending_cohorts':list(state['pending_cohorts']),'rows':rows}
 finally:db.rollback()

def inspect(folder,ident,timestamp=None):
 cid,policy=json.loads(ident);db=open_database(folder)
 try:
  db.execute('BEGIN');row=(db.execute('SELECT t,payload FROM decisions ORDER BY t DESC LIMIT 1').fetchone() if timestamp is None else db.execute('SELECT t,payload FROM decisions WHERE t=?',(timestamp,)).fetchone())
  if row is None:raise ValueError('decision not found')
  t,raw=row;v=json.loads(zlib.decompress(raw));prediction=v['predictions'].get(policy);intent=v['prepared_entry_intents'].get(cid,{}).get(policy)
  if prediction is None or intent is None:raise ValueError('cohort policy not present at decision')
  events=[json.loads(zlib.decompress(x[0])) for x in db.execute('SELECT payload FROM events WHERE account=? AND t IN (?,?) ORDER BY t,ordinal',(account_id(cid,policy),t,t+100))]
  return {'scope':'OWN COHORT INSPECTION','timestamp_ms':t,'cohort':cid,'policy':policy,'features':v['features'],'state':v['state'],'state_reset':v['state_reset'],'heads':v.get('heads'),'economic_heads':v.get('economic_heads'),'prediction':prediction,'prepared_entry_intent':intent,'on_time':v['on_time'],'risk_allowed':v['risk_allowed'],'events':events}
 finally:db.close()

def report(folder):
 import performance_fixture as p
 from matched_performance import daily_returns,paired,seed_dispersion
 from cohort_activity import summarize
 original=p.open_database;p.open_database=open_database
 try:result=p.report(folder)
 finally:p.open_database=original
 db=open_database(folder)
 try:
  db.execute('BEGIN');scope=json.loads(db.execute("SELECT v FROM meta WHERE k='signature'").fetchone()[0])['scope'];raw=db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone();state=json.loads(zlib.decompress(raw[0]))
  if state['timestamp_ms']!=result['timestamp_ms']:raise ValueError('report advanced during reading; retry')
  daily=daily_returns(db);result['matched_date_presets']=paired(daily,state['cohort_index'])
  result['matched_seed_dispersion']=seed_dispersion(result['matched_date_presets'],daily)
  result['cohort_review_schedule']=[{'cohort':cid,'t0_ms':v['t0'],'quality_30_day_ms':v['t0']+30*86400000,'descriptive_90_day_ms':v['t0']+90*86400000} for cid,v in sorted(state['cohort_index'].items())]
  activity=summarize(db,state)
  for row in result['accounts']:row['activity']=activity[row['key']]
 finally:db.close()
 result['status']='PRODUCTION PAPER PERFORMANCE' if scope=='production' else 'SYNTHETIC COHORT PERFORMANCE';result['limitations']=[x for x in result['limitations'] if not x.startswith('Exposure and full matched-date pair summaries')];result['limitations'].append('Review dates are scheduled only; long-horizon reviews and seed dispersion outside preset comparisons are not yet implemented.');return result
