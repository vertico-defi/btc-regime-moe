"""Publish only sanitized additive correction exports and verify remote blobs."""
import hashlib,json,os,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import publish5a
from worker5a import Context
ctx=Context();sha=lambda b:hashlib.sha256(b).hexdigest()
def command(cwd,*args,input_bytes=None):
 p=subprocess.run(args,cwd=cwd,input=input_bytes,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=420,env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GH_PROMPT_DISABLED':'1'})
 if p.returncode:raise RuntimeError('command failed '+args[0]+': '+p.stderr.decode(errors='replace')[-1000:])
 return p.stdout
seal=json.loads((HERE/'SOURCE_FROZEN_v2.json').read_text());archive=json.loads((HERE/'ARCHIVE_VERIFIED.json').read_text());inspection=json.loads((HERE/'INSPECTION_VERIFIED.json').read_text())
if seal['status']!='frozen_correction_source' or archive['status']!='pass_correction_archive' or inspection['status']!='pass_operational_inspection_amendment_local':raise ValueError('publication prerequisites')
for n,h in seal['files'].items():
 if sha((HERE/n).read_bytes())!=h:raise ValueError('source changed '+n)
if sha((HERE/'phase5a_annual_correction_review_small.zip').read_bytes())!=archive['sha256']:raise ValueError('archive changed')
checkout=publish5a._checkout_base(ROOT,create=False)/'checkout';prefix=publish5a._dest(ROOT)+'correction_v1/';dest=checkout/prefix
if dest.is_symlink():raise ValueError('unsafe correction destination')
dest.mkdir(parents=True,mode=0o700,exist_ok=True)
ignored=dest/'annual_corrected.csv'
if ignored.exists():
 if ignored.is_symlink() or ignored.read_bytes()!=publish5a.safe_text((HERE/'annual_corrected.csv').read_bytes(),ROOT):raise ValueError('unexpected ignored CSV; preserve it')
 ignored.unlink()
files=('PROTOCOL_CORRECTION.md','SOURCE_FROZEN.json','SOURCE_FROZEN_v2.json','FAILURE_01.json','DIAGNOSIS.json','NUMERICAL_VERIFIED.json','annual_corrected.json','CORRECTION.md','INTERPRETATION.md','OPERATIONAL_AMENDMENT.md','annual_correction.tex','standalone.tex','REPORT_VERIFIED.json','INSPECTION_CASES.json','INSPECTION_COMPARE.json','INSPECTION_TIMES.json','INSPECTION_VERIFIED.json')+tuple(seal['files'])+('publication_retry.py','publication_retry_guard.py','PUBLICATION_RETRY_FROZEN.json')
payload={}
for name in dict.fromkeys(files):
 p=HERE/name
 if p.is_symlink() or not p.is_file():raise ValueError('unsafe export '+name)
 b=publish5a.safe_text(p.read_bytes(),ROOT)
 if name.endswith('.json'):publish5a._assert_aggregate(json.loads(b))
 payload[name]=b
summary={k:archive[k] for k in ('status','sha256','bytes','members','crc','exact_manifest','network_isolated','under_10_MiB','prior_archive_sha256','source_freeze_sha256')};summary['offline_verifiers']=len(archive['independent']);publish5a._assert_aggregate(summary)
payload['archive_summary.json']=(json.dumps(summary,sort_keys=True,indent=2)+'\n').encode()
manifest={'schema':'phase5a-correction-public-export-v1','files':{n:{'bytes':len(b),'sha256':sha(b)} for n,b in sorted(payload.items())},'exclusions':['private observations','daily panels','individual records','model checkpoints','credentials','PDF','ZIP','operational logs'],'supersedes':['final_results/review/tables/annual_metrics.json gross_return','results_handoff/RESULTS.md annual sensitivity']}
payload['EXPORT_MANIFEST.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
for name,b in payload.items():
 p=dest/name
 if p.is_symlink() or p.parent!=dest:raise ValueError('unsafe export destination')
 if p.exists():
  if p.is_symlink() or p.read_bytes()!=b:raise ValueError('existing export differs '+name)
 else:
  with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
allow=HERE/'publication_allowlist.json';allow.write_text(json.dumps(sorted(prefix+n for n in payload))+'\n')
args=('python3','-B','thesis/publication/publish.py','--checkout',str(checkout),'--allowlist',str(allow))
if not ctx.guard():raise RuntimeError('lost guard')
command(checkout,*args,'--dry-run');out=json.loads(command(checkout,*args,'--message','Publish Phase 5A annual return correction and inspection amendment'));commit=out['commit']
if out['status'] not in ('published','unchanged'):raise ValueError('publication failed')
command(checkout,'git','fetch','--no-tags','origin','refs/heads/main');remote=command(checkout,'git','rev-parse','FETCH_HEAD').decode().strip()
command(checkout,'git','merge-base','--is-ancestor',commit,remote)
changed=command(checkout,'git','diff-tree','--no-commit-id','--name-only','-r',commit).decode().splitlines();expected=sorted(prefix+n for n in payload)
if out['status']=='published' and sorted(changed)!=expected:raise ValueError('publication scope mismatch')
if set(command(checkout,'git','ls-tree','-r','--name-only',commit,'--',prefix).decode().splitlines())!=set(expected):raise ValueError('remote inventory mismatch')
for n,b in payload.items():
 if not ctx.guard():raise RuntimeError('lost guard')
 path=prefix+n;remote_bytes=command(checkout,'git','show',commit+':'+path);oid=command(checkout,'git','hash-object','--stdin',input_bytes=b).decode().strip();actual=command(checkout,'git','rev-parse',commit+':'+path).decode().strip()
 if sha(remote_bytes)!=sha(b) or oid!=actual:raise ValueError('remote file mismatch '+n)
result={'status':'pass_correction_publication','utc':datetime.now(timezone.utc).isoformat(),'commit':commit,'remote_head':remote,'url':'https://github.com/vertico-defi/btc-regime-moe/commit/'+commit,'files':len(payload),'source_freeze_sha256':sha((HERE/'SOURCE_FROZEN_v2.json').read_bytes()),'archive_sha256':archive['sha256'],'scope':prefix}
with (HERE/'PUBLICATION_VERIFIED.json').open('x') as out:json.dump(result,out,sort_keys=True,indent=2);out.write('\n')
print(json.dumps(result,sort_keys=True),flush=True)
