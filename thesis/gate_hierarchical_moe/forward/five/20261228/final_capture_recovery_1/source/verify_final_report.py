"""Independent checks of a private final-report draft, not final acceptance."""
import csv,hashlib,json,math,os,statistics,subprocess
from datetime import datetime,timezone
from decimal import Decimal
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
KEYS={f'{a}.{s}' for a in ('F','A','N','S','Aj','Nj') for s in (42,43,44)}

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def close(a,b):return math.isclose(float(a),float(b),rel_tol=1e-10,abs_tol=1e-12)
def verify(capture,report,*,scope,interim_raw=None,identity_raw=None):
 capture=Path(capture).absolute();report=Path(report).absolute();project=ROOT.parent.parent
 if scope=='synthetic':
  if ROOT/'tmp/synthetic' not in capture.parents:raise ValueError('synthetic capture scope required')
 elif scope=='production':
  if project!=Path.home()/'TradingUni' or capture.parent!=project/'thesis_evidence/gate_forward_original18':raise ValueError('production capture scope required')
 else:raise ValueError('invalid report scope')
 if capture.resolve()!=capture or report.resolve()!=report or capture.is_symlink() or report.is_symlink() or report.parent!=capture or capture.stat().st_uid!=os.getuid() or report.stat().st_uid!=os.getuid() or capture.stat().st_mode&0o077 or report.stat().st_mode&0o077:raise ValueError('unsafe report scope')
 if scope=='production' or interim_raw is not None or identity_raw is not None:
  import capture_final_snapshot
  if capture_final_snapshot.verify_existing(capture,interim_raw,identity_raw).get('status')!='partial_capture_integrity_only':raise ValueError('capture integrity is unconfirmed')
 def safe(folder,name):
  if not isinstance(name,str) or Path(name).name!=name:raise ValueError('unsafe manifest name')
  p=folder/name
  if p.is_symlink() or not p.is_file():raise ValueError('missing or unsafe file')
  return p
 cap_manifest=safe(capture,'MANIFEST.json');cm=json.loads(cap_manifest.read_bytes());snapshot=safe(capture,'final_snapshot.json')
 if cm.get('status')!='private_final_snapshot_partial_verification_only' or cm.get('files',{}).get('final_snapshot.json')!=sha(snapshot):raise ValueError('capture manifest mismatch')
 manifest_path=safe(report,'REPORT_MANIFEST.json');manifest=json.loads(manifest_path.read_bytes())
 if manifest.get('status')!='draft_requires_independent_acceptance' or not isinstance(manifest.get('files'),dict):raise ValueError('invalid report manifest')
 for name,digest in manifest['files'].items():
  if sha(safe(report,name))!=digest:raise ValueError('report file hash mismatch')
 for name in ('accounts.csv','summary.csv','daily_returns.csv','metrics.json','provenance.json','original18_section.tex','original18_report.pdf'):
  if name not in manifest['files']:raise ValueError('report member omitted from manifest')
 snap=json.loads(snapshot.read_bytes());cp=snap['checkpoint'];signature=snap['signature'];events=snap['events'];marks=snap['midnight_marks'];rows=snap['rows']
 provenance=json.loads(safe(report,'provenance.json').read_bytes())
 if provenance.get('capture_manifest_sha256')!=sha(cap_manifest) or provenance.get('snapshot_sha256')!=sha(snapshot) or provenance.get('signature')!=signature or provenance.get('source_code_sha256')!=snap.get('source_code_sha256'):raise ValueError('report provenance binding differs')
 if snap.get('kind')!='final_after_retirement' or len(rows)!=18 or {r['account'] for r in rows}!=KEYS or set(cp['accounts'])!=KEYS:raise ValueError('snapshot roster differs')
 for event in events:
  if not isinstance(event,list) or len(event)!=3 or event[1] not in KEYS:raise ValueError('unexpected event account')
 coverage=snap.get('coverage')
 if coverage is not None:
  if coverage.get('status')!='partial_final_coverage_only':raise ValueError('invalid coverage status')
  if cm.get('files',{}).get('coverage.json')!=sha(safe(capture,'coverage.json')) or json.loads((capture/'coverage.json').read_bytes())!=coverage:raise ValueError('coverage file mismatch')
  minutes=snap['minute_metadata'];sessions=snap['session_metadata'];last=-1;ontime=[]
  for item in minutes:
   t=item.get('t');finished=item.get('finished_ms');flag=item.get('on_time')
   if type(t) is not int or t%60000 or t<=last or t>cp['t'] or type(finished) is not int or type(flag) is not bool or flag!=(t<=finished<t+100):raise ValueError('coverage decision mismatch')
   last=t
   if flag:ontime.append(t)
  first=rows[0]['first_decision_utc'];first_ms=None if first is None else round(datetime.fromisoformat(first).timestamp()*1000)
  if (first_ms is None)!=(not ontime) or (ontime and ontime[0]!=first_ms):raise ValueError('coverage first decision mismatch')
  active={};unmatched_starts=unmatched_stops=0;last=-1
  for item in sessions:
   t=item.get('t');pid=item.get('pid');kind=item.get('event')
   if type(t) is not int or t<last or type(pid) is not int or pid<=0 or kind not in ('start','stop'):raise ValueError('coverage session mismatch')
   last=t
   if kind=='start':
    if pid in active:unmatched_starts+=1
    active[pid]=t
   elif pid in active:del active[pid]
   else:unmatched_stops+=1
  if not sessions or sessions[-1]['event']!='stop' or sessions[-1]['t']<cp['t']:raise ValueError('coverage final stop missing')
  gaps=[json.loads(raw).get('t') for _,_,raw in events if json.loads(raw).get('event')=='gap_start']
  expected={'recorded_decisions':len(minutes),'on_time_decisions':len(ontime),'late_or_unavailable_decisions':len(minutes)-len(ontime),'missed_slots':cp['missed'],'recorded_account_gap_events':len(gaps),'distinct_gap_event_times':len(set(gaps)),'session_records':len(sessions),'unmatched_starts':unmatched_starts+len(active),'unmatched_stops':unmatched_stops,'final_session_stop_ms':sessions[-1]['t']}
  if any(coverage.get(k)!=v for k,v in expected.items()):raise ValueError('coverage count mismatch')
 elif scope=='production':raise ValueError('final coverage metadata required')
 with safe(report,'accounts.csv').open(newline='') as f:account_rows=list(csv.DictReader(f))
 with safe(report,'summary.csv').open(newline='') as f:group_rows=list(csv.DictReader(f))
 with safe(report,'daily_returns.csv').open(newline='') as f:daily_rows=list(csv.DictReader(f))
 if len(account_rows)!=18 or {r['account'] for r in account_rows}!=KEYS or len(group_rows)!=6 or {r['method'] for r in group_rows}!={'F','A','N','S','Aj','Nj'}:raise ValueError('export inventory differs')
 rows_by={r['account']:r for r in rows};out_by={r['account']:r for r in account_rows};daily_by={}
 for d in daily_rows:
  key=(d['account'],d['utc'])
  if key in daily_by or d['account'] not in KEYS:raise ValueError('duplicate or invalid daily row')
  daily_by[key]=d
 expected_daily=0
 for key in sorted(KEYS):
  row=rows_by[key];out=out_by[key];state=cp['accounts'][key];account_events=[];last=-1
  for t,k,raw in events:
   if type(t) is not int or t<last or t>cp['t']:raise ValueError('event order differs')
   last=t
   if k==key:
    e=json.loads(raw)
    if e.get('key')!=key or e.get('t')!=t:raise ValueError('event identity differs')
    account_events.append((t,e))
  first=row.get('first_decision_utc');origin=round(datetime.fromisoformat(first).timestamp()*1000) if first else cp['t'];balance=float(signature['start']);position=None;count_in=count_out=0;idx=0;previous=None;returns=[]
  def through(t):
   nonlocal idx,balance,position,count_in,count_out
   while idx<len(account_events) and account_events[idx][0]<=t:
    e=account_events[idx][1];kind=e.get('event')
    if kind=='entry':
     if position is not None:raise ValueError('duplicate entry')
     position=(float(e['price']),float(e['qty']));count_in+=1
    elif kind=='exit':
     if position is None:raise ValueError('exit without entry')
     entry,qty=position;balance+=qty*(float(e['price'])-entry);position=None;count_out+=1
     if not close(balance,e['equity']):raise ValueError('exit equity differs')
    idx+=1
  last_mark=-1
  for t,book in marks:
   if type(t) is not int or t%86400000 or t<=last_mark or t>cp['t']:raise ValueError('invalid midnight chronology')
   last_mark=t;through(t)
   if t<origin:continue
   utc=datetime.fromtimestamp(t/1000,timezone.utc).isoformat();observed=daily_by.get((key,utc));expected_daily+=1
   if observed is None:raise ValueError('daily return missing')
   valid=isinstance(book,(tuple,list)) and len(book)==2 and None not in book
   if valid:
    bid,ask=map(Decimal,book)
    if not bid.is_finite() or not ask.is_finite() or not 0<bid<ask:raise ValueError('invalid midnight mark')
    mid=float((bid+ask)/2);value=balance+(position[1]*(mid-position[0]) if position is not None else 0)
   else:value=None
   status='valid' if value is not None and previous is not None else 'missing_midnight_mark' if value is None else 'no_previous_valid_midnight'
   if observed['status']!=status:raise ValueError('daily status mismatch')
   if status=='valid':
    result=value/previous-1;returns.append(result)
    if not observed['return'] or not close(observed['return'],result):raise ValueError('daily return mismatch')
   elif observed['return']!='':raise ValueError('missing return fabricated')
   previous=value
  through(cp['t'])
  if idx!=len(account_events) or position is not None or state['position']!=0 or state['pending_side'] or state['pending_reason'] or state['gap_ms'] or state['halted']:raise ValueError('final position not flat')
  if count_in!=count_out or count_out!=row['trades'] or 2*count_out!=row['turnover'] or not close(balance,row['cash']) or not close(row['cash'],state['cash']) or not close(row['cash'],row['equity']):raise ValueError('event accounting mismatch')
  if not close(row['gross_return'],row['equity']/state['start']-1) or not close(row['max_drawdown'],state['max_drawdown']) or len(returns)!=row['daily_n']:raise ValueError('account metric mismatch')
  deviation=statistics.stdev(returns) if len(returns)>1 else 0;sr=math.sqrt(365)*statistics.mean(returns)/deviation if deviation else None
  if (sr is None)!=(row['annualized_sharpe'] is None) or (sr is not None and not close(sr,row['annualized_sharpe'])):raise ValueError('Sharpe mismatch')
  for field in ('cash','equity','gross_return','max_drawdown','turnover','trades','daily_n'):
   if not close(out[field],row[field]):raise ValueError('account CSV mismatch')
  if out['side']!=row['side']:raise ValueError('account side mismatch')
  if out['annualized_sharpe']!=('' if row['annualized_sharpe'] is None else str(row['annualized_sharpe'])):raise ValueError('account CSV Sharpe mismatch')
  for field in ('asof_utc','first_decision_utc','flags'):
   if field in row and out.get(field)!=('' if row[field] is None else str(row[field])):raise ValueError('account CSV coverage mismatch')
  for field in ('missing_midnights','skipped_days','missed_slots'):
   if field in row and not close(out[field],row[field]):raise ValueError('account CSV coverage mismatch')
 if expected_daily!=len(daily_rows):raise ValueError('unexpected daily rows')
 for group in group_rows:
  items=[r for r in rows if r['account'].split('.')[0]==group['method']]
  if len(items)!=3 or int(group['seeds'])!=3:raise ValueError('seed group mismatch')
  checks={'mean_equity':[r['equity'] for r in items],'mean_return_pct':[100*r['gross_return'] for r in items],'mean_drawdown_pct':[100*r['max_drawdown'] for r in items],'mean_turnover':[r['turnover'] for r in items],'mean_trades':[r['trades'] for r in items]}
  for field,values in checks.items():
   if not close(group[field],math.fsum(values)/3):raise ValueError('group mean mismatch')
  returns=[100*r['gross_return'] for r in items]
  if not close(group['return_min_pct'],min(returns)) or not close(group['return_max_pct'],max(returns)):raise ValueError('seed range mismatch')
 text=subprocess.run(['pdftotext','-layout',str(safe(report,'original18_report.pdf')),'-'],capture_output=True,text=True,timeout=30)
 if text.returncode or 'Short prospective paper-trading evaluation' not in text.stdout or any(k not in text.stdout for k in KEYS):raise ValueError('PDF text inventory mismatch')
 if coverage is not None:
  flat=' '.join(text.stdout.split())
  if f"{coverage['recorded_decisions']} decisions" not in flat or f"{coverage['late_or_unavailable_decisions']} late or unavailable decisions" not in flat or f"{coverage['session_records']} session records" not in flat:raise ValueError('PDF coverage mismatch')
 lines=[line.split() for line in text.stdout.splitlines()]
 for key,row in rows_by.items():
  matches=[line for line in lines if line and line[0]==key]
  if len(matches)!=1:raise ValueError('PDF account row mismatch')
  line=matches[0];expected=[key,f"{cp['accounts'][key]['start']:.2f}",f"{row['cash']:.2f}",f"{row['equity']:.2f}",row['side'],f"{100*row['gross_return']:+.3f}"]
  if line[:6]!=expected or line[-3:]!=[f"{100*row['max_drawdown']:.3f}",str(row['turnover']),str(row['trades'])]:raise ValueError('PDF account values mismatch')
  expected_sharpe=None if row['daily_n']<30 or row['annualized_sharpe'] is None else f"{row['annualized_sharpe']:.3f}"
  if len(line)<11 or (line[6] not in ('–','—','-','--') if expected_sharpe is None else line[6]!=expected_sharpe) or line[7]!=f"({row['daily_n']})":raise ValueError('PDF account Sharpe mismatch')
 for group in group_rows:
  phase='3B' if group['method'] in ('Aj','Nj') else '3A';matches=[line for line in lines if len(line)>2 and line[:2]==[phase,group['method']]]
  if len(matches)!=1:raise ValueError('PDF group row mismatch')
  line=matches[0];expected=[phase,group['method'],group['seeds'],f"{float(group['mean_equity']):.2f}",f"{float(group['mean_return_pct']):+.3f}",f"{float(group['return_min_pct']):+.3f}",'to',f"{float(group['return_max_pct']):+.3f}",f"{float(group['mean_drawdown_pct']):.3f}",f"{float(group['mean_turnover']):.2f}",f"{float(group['mean_trades']):.2f}"]
  if line[:11]!=expected or line[11:]!=['per','account']:raise ValueError('PDF group values mismatch')
 return {'status':'partial_independent_report_checks_only','accounts':18,'groups':6,'daily_rows':len(daily_rows),'capture_manifest_sha256':sha(cap_manifest),'report_manifest_sha256':sha(manifest_path),'limitations':['Not retirement or provenance acceptance.','Fine-grid drawdown, late-decision coverage and real PDF visual review remain outstanding.']}
