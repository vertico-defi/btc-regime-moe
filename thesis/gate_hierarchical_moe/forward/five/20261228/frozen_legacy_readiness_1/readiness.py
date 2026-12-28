"""Read-only frozen-v1 decision readiness; never controls or signs anything.

This is not a transition controller, a user authorization, or evidence that a
public source has been frozen. All live action remains separately disabled.
"""
import contextlib,datetime,hashlib,io,json,os,sqlite3,sys,time,urllib.request
from html.parser import HTMLParser
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'src';sys.path.insert(0,str(SRC))
import handover_preflight,standby_readiness
PAGE='https://vertico-defi.github.io/crypto-research-portfolio/live/'
SCRIPT='https://vertico-defi.github.io/crypto-research-portfolio/assets/live-research.js'
PILOT_SHA256='14f2de2aff743b1479fd745c17294efddd2135f6150b501be1b0a1aeb9f4c590'

class Text(HTMLParser):
 def __init__(self):super().__init__();self.skip=0;self.parts=[]
 def handle_starttag(self,tag,attrs):
  if tag in ('script','style'):self.skip+=1
 def handle_endtag(self,tag):
  if tag in ('script','style') and self.skip:self.skip-=1
 def handle_data(self,data):
  if not self.skip and data.strip():self.parts.append(' '.join(data.split()))

def website(page,script):
 if not isinstance(page,bytes) or not isinstance(script,bytes):raise ValueError('website bytes required')
 parser=Text();parser.feed(page.decode('utf-8'));text=' '.join(parser.parts).lower();js=script.decode('utf-8')
 claims=[x for x in ('live strategy monitor','current public paper positions','same live btc/usdt market') if x in text]
 stale=all(x in js for x in ("'Fresh'","'Delayed'","'Stale'",'180000','600000','Source observation','Last inference'))
 return {'page_sha256':hashlib.sha256(page).hexdigest(),'script_sha256':hashlib.sha256(script).hexdigest(),'age_and_timestamp_code_present':stale,'present_tense_live_claims':claims,'independently_reviewed_historical':False,'limitations':['Static keyword inspection cannot certify that public copy is historical.','Browser behavior, RPC availability and future deployments require independent verification.']}

def get(url):
 req=urllib.request.Request(url,headers={'User-Agent':'GateMoE-readiness-review/1.0'})
 with urllib.request.urlopen(req,timeout=12) as response:
  if response.geturl()!=url:raise ValueError('unexpected public-site redirect')
  data=response.read(2*1024*1024+1)
 if len(data)>2*1024*1024:raise ValueError('public asset too large')
 return data

def pending_status(path):
 p=Path(path)
 if p.is_symlink() or not p.is_file():return {'status':'unavailable'}
 obj=json.loads(p.read_bytes())
 return {'status':'done_at_observation' if obj.get('done') is True else 'in_flight_or_unresolved','sequence':obj.get('sequence'),'recorded_commit_signatures':len(obj.get('commit_signatures') or [])}

def archive_status(path):
 p=Path(path)
 if p.is_symlink() or not p.is_file():return {'status':'unavailable'}
 db=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=2)
 try:
  db.execute('PRAGMA query_only=ON');row=db.execute('SELECT sequence,source_ms,block_time,slot,signature FROM observations ORDER BY sequence DESC LIMIT 1').fetchone()
 finally:db.close()
 if row is None:return {'status':'empty'}
 utc=lambda t:datetime.datetime.fromtimestamp(t,datetime.timezone.utc).isoformat()
 return {'status':'latest_independently_archived_not_necessarily_latest_publication','sequence':row[0],'source_utc':utc(row[1]/1000),'block_utc':None if row[2] is None else utc(row[2]),'slot':row[3],'signature_present':bool(row[4])}

def controller_state():
 lease=(SRC/'original_writer_lease.py').read_text();worker=(SRC/'active_worker.py').read_text();transition=(SRC/'standby_transition_worker.py').read_text()
 return {'production_lease_disabled':'production lease disabled: authenticated publisher and handover authority not implemented' in lease,'worker_fixture_only':"only isolated synthetic lifecycle is currently verified" in worker,'transition_fixture_only':"only isolated synthetic transition is currently verified" in transition,'limitations':['Source markers identify explicit disabled gates; they do not prove the absence or correctness of other implementations.']}

def evaluate(preflight,prerequisites,site,pending,controller,pilot_authenticated):
 blockers=[]
 if pilot_authenticated is not True or prerequisites.get('checks',{}).get('pilot_independent_recovery') is not True:blockers.append('accepted pilot recovery evidence is not verified')
 if prerequisites.get('checks',{}).get('unchanged_capacity_and_source_preflight') is not True:blockers.append('capacity or source preflight failed')
 if preflight.get('legacy_writer_identity_confirmed') is not True:blockers.append('original writer identity is not verified')
 if preflight.get('legacy_checkpoint_aggregate',{}).get('flat_no_pending') is not True:blockers.append('fresh original flat/no-pending checkpoint is absent')
 if preflight.get('standby_ready') is not True:blockers.append('standby clock and empty ownership are not ready')
 if site.get('independently_reviewed_historical') is not True:blockers.append('public display requires separately authorized historical-copy review')
 if pending.get('status')!='done_at_observation':blockers.append('publisher work is in flight or unresolved at observation')
 if controller.get('production_integration_verified') is not True:blockers.append('production lease, worker and controller integration remains unverified')
 blockers.append('one-time live-action authorization has not been supplied')
 return {'status':'not_ready_for_live_handover','selected_policy':'proposed_frozen_legacy_v1','blockers':blockers,'limitations':['Point-in-time checks are not a safe retirement boundary.','A genuine production controller, publisher pause and authenticated approval are not implemented or executed.','No live action, signing, wallet access or transaction is performed.']}

def main():
 if Path(sys.executable).resolve()!=(ROOT.parent/'macrohft_benchmark/.venv311/bin/python').resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
 output=io.StringIO()
 with contextlib.redirect_stdout(output):handover_preflight.main()
 preflight=json.loads(output.getvalue());prerequisites=standby_readiness.inspect();site=website(get(PAGE),get(SCRIPT));publisher=ROOT.parent/'solana_research_publisher';pending=pending_status(publisher/'state/pending.json');archive=archive_status(publisher/'archive/private/archive.sqlite3');controller=controller_state();pilot=ROOT/'pilot/<PILOT_RECEIPT_DIRECTORY>/PILOT_RECOVERY_INDEPENDENT.json';pilot_authenticated=pilot.is_file() and not pilot.is_symlink() and hashlib.sha256(pilot.read_bytes()).hexdigest()==PILOT_SHA256;decision=evaluate(preflight,prerequisites,site,pending,controller,pilot_authenticated)
 return {'observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'preflight':preflight,'prerequisites':prerequisites,'pilot_receipt_sha256_authenticated':pilot_authenticated,'public_display':site,'publisher_pending':pending,'last_independent_archive':archive,'controller':controller,'decision':decision}
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
