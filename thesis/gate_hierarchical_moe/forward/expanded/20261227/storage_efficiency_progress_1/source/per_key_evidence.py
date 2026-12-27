"""Index already-verified bounded evidence by policy; never approves enrollment."""
import hashlib,json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from reference_roster import REFERENCE_SOURCE
PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def only(rows,predicate):
 found=[x for x in rows if predicate(x)]
 if len(found)!=1:raise ValueError('missing or duplicate evidence cell')
 return found[0]
def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 base=ROOT/'receipts';summary_path=base/'HISTORICAL_33_EVIDENCE.json';summary=read(summary_path)
 if summary.get('status')!='pass_bounded_historical_subset_evidence_only' or summary.get('code_sha256')!=sha(HERE/'historical_subset_evidence.py'):raise ValueError('subset evidence provenance mismatch')
 for name,digest in summary['receipt_sha256'].items():
  p=base/name
  if p.parent!=base or p.is_symlink() or sha(p)!=digest:raise ValueError('historical receipt changed')
 roster=list(REFERENCE_SOURCE)+[f'6A.{p}.p20.e{s}' for s in (42,43,44) for p in ('G','GC','H','S','P')]
 if summary['roster']!=roster or len(set(roster))!=33:raise ValueError('roster mismatch')
 refs=read(base/'PARTIAL_REFERENCE_PARITY.json')['checks'];ref_segments=read(base/'PARTIAL_REFERENCE_SEGMENTS.json')['cells'];calls=read(base/'PARTIAL_6A_CALLS.json')['cells'];segments=read(base/'PARTIAL_6A_SEGMENTS.json')['cells'];target=read(base/'PARTIAL_INTEGRATED6A_TARGET_PARITY.json');out=base/'per_key';out.mkdir(mode=0o700,parents=True,exist_ok=True)
 for key in roster:
  parts=key.split('.');seed=int(parts[-1][1:])
  if key.startswith('REFERENCE.'):
   arm=parts[1];phase='phase3a' if arm in ('F','A','N','S') else 'phase3b';r=only(refs,lambda x:phase in x['run'] and x['seed']==seed and arm in x['arms']);seg=only(ref_segments,lambda x:x['seed']==seed and x['arm']==arm)
   if r['rows']<96 or r['max_abs_p']>1e-12 or r['max_abs_b']>1e-6:raise ValueError('reference parity failure')
   evidence={'historical_origins':r['rows'],'max_direction_error':r['max_abs_p'],'max_breakout_error':r['max_abs_b'],'segment':seg}
  else:
   policy=parts[1];c=only(calls,lambda x:x['seed']==seed and x['policy']==policy);seg=only(segments,lambda x:x['seed']==seed and x['policy']==policy)
   if c['rows']!=522725 or c['call_mismatches'] or target['origins']<96 or target['call_mismatches'] or target['max_abs']['6A']>1e-12:raise ValueError('6A parity failure')
   evidence={'historical_origins':target['origins'],'max_direction_error':target['max_abs']['6A'],'scheduled_call_rows':c['scheduled'],'call_mismatches':c['call_mismatches'],'segment':seg}
  if seg['duration_ms']!=7200000 or seg['max_abs_equity']>2e-10 or seg['order_mismatches'] or seg['position_mismatches']:raise ValueError('account segment failure')
  row={'status':'pass_bounded_historical_per_key_only','key':key,'summary_sha256':sha(summary_path),'index_code_sha256':sha(Path(__file__)),'evidence':evidence,'limitations':['Bounded historical evidence only. Not a complete source inventory, pilot, alias proof, enrollment or production acceptance.']};data=(json.dumps(row,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();path=out/(key+'.json')
  try:fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
  except FileExistsError:
   if path.is_symlink() or path.read_bytes()!=data:raise ValueError('existing per-key receipt differs')
  else:
   with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':'pass_bounded_historical_per_key_only','keys':len(roster),'scope':'historical_only_not_enrollment'}))
if __name__=='__main__':main()
