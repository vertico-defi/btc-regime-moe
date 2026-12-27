"""Synthetic-only dual-version snapshot adapter; never publishes or accesses secrets."""
import importlib.util,json,sqlite3,time,zlib
from datetime import datetime,timezone
from decimal import Decimal
from pathlib import Path
from account import Account
ROOT=Path(__file__).resolve().parents[1];PUBLISHER=ROOT.parent/'solana_research_publisher';ROSTER=('VOL','NET','FIX','GATE','REG')
NAMES={'VOL':'volatility continuation','NET':'single directional network','FIX':'fixed four-expert mixture','GATE':'nonlinear four-expert gate','REG':'filtered-regime economic heads'}
def checked(path):
 p=Path(path).absolute();base=ROOT/'tmp/synthetic'
 if base not in p.parents or p.resolve()!=p or p.is_symlink():raise ValueError('synthetic fixture required')
 return p
def read_legacy_v1(path,now_ms=None):
 p=checked(path);module_path=PUBLISHER/'snapshot.py';spec=importlib.util.spec_from_file_location('synthetic_legacy_publisher_snapshot',module_path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 return module.read_snapshot(p,now_ms=now_ms)
def read_five_v2(folder,now_ms=None):
 folder=checked(folder);db=sqlite3.connect((folder/'paper.sqlite3').as_uri()+'?mode=ro',uri=True);db.execute('PRAGMA query_only=ON')
 try:
  db.execute('BEGIN');signature=json.loads(db.execute("SELECT v FROM meta WHERE k='signature'").fetchone()[0]);state=json.loads(zlib.decompress(db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone()[0]));tick=db.execute('SELECT t,bid,ask FROM ticks ORDER BY t DESC LIMIT 1').fetchone();minute=db.execute('SELECT t,payload FROM decisions ORDER BY t DESC LIMIT 1').fetchone()
  if signature['scope']!='synthetic' or tuple(signature['signature']['roster'])!=ROSTER or not tick or tick[0]!=state['timestamp_ms'] or state['cohort_index']['five']['roster']!=list(ROSTER):raise ValueError('incompatible synthetic five-account journal')
  inference=json.loads(zlib.decompress(minute[1]))['finished_ms'] if minute else None;t=tick[0];now_ms=t if now_ms is None else now_ms
  if type(now_ms) is not int or now_ms<t or (inference is not None and (type(inference) is not int or inference>now_ms)):raise ValueError('invalid snapshot time')
  mid=None if None in tick[1:] else float((Decimal(tick[1])+Decimal(tick[2]))/2);portfolios=[]
  for policy in ROSTER:
   key=json.dumps(['five',policy],ensure_ascii=True,separators=(',',':'));a=Account.from_dict(state['accounts'][key]);view=a.snapshot(mid)
   if a.start!=10000 or (not a.halted and a.last_ms!=t):raise ValueError('account state mismatch')
   portfolios.append({'model_id':policy,'architecture':NAMES[policy],'upstream_seed':42,'initial_equity':a.start,'equity':view['equity'],'cumulative_return':view['gross_return'],'realized_pnl':a.cash-a.start,'unrealized_pnl':view['unrealized'],'max_drawdown':view['max_drawdown'],'position':a.position,'trades':a.trades,'turnover':a.turnover,'last_inference_ms':inference,'status':'unavailable' if a.halted or view['equity'] is None or inference is None else 'stale' if now_ms-t>180000 or now_ms-inference>180000 else 'available'})
  return {'schema_version':2,'experiment_id':'gate-moe-forward-five','market':'BTC/USDT','exchange':'Gate','source_timestamp_ms':t,'snapshot_timestamp_ms':now_ms,'last_inference_ms':inference,'first_decision_utc':datetime.fromtimestamp(state['cohort_index']['five']['t0']/1000,timezone.utc).isoformat(),'portfolio_count':5,'missed_grid_slots':state['missed'],'portfolios':portfolios,'wire_compatibility':'legacy_v1_wire_format_cannot_encode_five_accounts'}
 finally:db.close()
