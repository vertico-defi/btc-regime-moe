"""Independent, read-only acceptance audit of the corrected Phase 5A evidence."""
import hashlib,json,os,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import archive5a,supervisor5a
from worker5a import Context
ctx=Context();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
 if p.is_symlink() or not p.is_file():raise ValueError('unsafe/missing receipt '+str(p))
 return json.loads(p.read_text())
def command(cwd,*args,input_bytes=None):
 p=subprocess.run(args,cwd=cwd,input=input_bytes,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=420,env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GH_PROMPT_DISABLED':'1'})
 if p.returncode:raise RuntimeError('independent Git verification failed: '+p.stderr.decode(errors='replace')[-1000:])
 return p.stdout
old=read(ROOT/'CODE_MANIFEST.json');science=read(ROOT/'SCIENCE_COMPLETE.json');design=ROOT/'DESIGN_FROZEN.json'
if len(old)!=88 or len(science['files'])!=402 or sha(design)!=science['design_sha256']:raise ValueError('original inventory')
for n,h in old.items():
 if not ctx.guard() or sha(ROOT/'phase5a_runner'/n)!=h:raise ValueError('original source changed '+n)
for n,h in science['files'].items():
 if sha(ROOT/n)!=h:raise ValueError('original science changed '+n)
if (ROOT/'phase5a_runner/src/inspect5a.py').exists():raise ValueError('original entrypoint changed')
seal=read(HERE/'SOURCE_FROZEN_v2.json');v1=read(HERE/'SOURCE_FROZEN.json');retry=read(HERE/'PUBLICATION_RETRY_FROZEN.json')
if seal['status']!='frozen_correction_source' or seal['prior_source_freeze_sha256']!=sha(HERE/'SOURCE_FROZEN.json') or retry['scientific_source_freeze_sha256']!=sha(HERE/'SOURCE_FROZEN_v2.json') or seal['scientific_definitions_changed'] is not False:raise ValueError('correction source lineage')
for n,h in v1['files'].items():
 if sha(HERE/'source_v1'/n)!=h:raise ValueError('original correction source changed '+n)
for n,h in seal['files'].items():
 if sha(HERE/n)!=h:raise ValueError('corrected source changed '+n)
for n,h in retry['files'].items():
 if sha(HERE/n)!=h:raise ValueError('publication retry source changed '+n)
for n,h in seal['evidence'].items():
 if sha(HERE/n)!=h:raise ValueError('correction evidence changed '+n)
num=read(HERE/'NUMERICAL_VERIFIED.json');report=read(HERE/'REPORT_VERIFIED.json');inspection=read(HERE/'INSPECTION_VERIFIED.json');archive=read(HERE/'ARCHIVE_VERIFIED.json');pub=read(HERE/'PUBLICATION_VERIFIED.json')
if num['status']!='pass_independent_numerical_reconciliation' or any(num[k]!=v for k,v in {'annual_accounts':108,'inherited_accounts':54,'daily_returns':39456,'linked_paths':36,'annual_rows':12,'contrasts':10,'bootstrap_intervals':30,'bootstrap_draws_per_block':5000}.items()):raise ValueError('numerical inventory')
if num['max_account_terminal_error']>2e-10 or num['max_bootstrap_abs_error']>1e-10:raise ValueError('scientific tolerance')
if report['status']!='pass_additive_correction_report' or not report['pdf_no_shell_escape'] or report['layout_warnings'] or inspection['status']!='pass_operational_inspection_amendment_local':raise ValueError('report or inspection status')
for n,h in report['files'].items():
 if sha(HERE/n)!=h:raise ValueError('report changed '+n)
for name,key in (('OPERATIONAL_AMENDMENT.md','amendment_sha256'),('INSPECTION_CASES.json','cases_sha256'),('INSPECTION_COMPARE.json','comparison_sha256'),('INSPECTION_TIMES.json','timestamps_sha256'),('test_inspector_hash.py','tamper_test_sha256')):
 if sha(HERE/name)!=inspection[key]:raise ValueError('inspection evidence changed '+name)
z=HERE/'phase5a_annual_correction_review_small.zip'
if archive['status']!='pass_correction_archive' or sha(z)!=archive['sha256'] or z.stat().st_size!=archive['bytes'] or archive5a.verify_zip(z)!=archive['members'] or archive['source_freeze_sha256']!=sha(HERE/'SOURCE_FROZEN_v2.json') or not archive['network_isolated'] or len(archive['independent'])!=10:raise ValueError('correction archive')
off=archive['independent']['offline_correction5a.py']
if off['status']!='pass_independent_correction_review' or not off['faulty_slice_fixture_rejected'] or not off['latex_rebuilt'] or any(off[k]!=v for k,v in {'annual_accounts':108,'daily_records':39456,'linked_paths':36,'intervals':30}.items()):raise ValueError('independent correction review')
if pub['status']!='pass_correction_publication' or pub['archive_sha256']!=archive['sha256'] or pub['source_freeze_sha256']!=sha(HERE/'SOURCE_FROZEN_v2.json'):raise ValueError('publication binding')
checkout=Path('/tmp/phase5a-publication-f347ff6454018ba0126d/checkout');commit=pub['commit'];prefix=pub['scope'];allow=read(HERE/'publication_allowlist.json')
command(checkout,'git','fetch','--no-tags','origin','refs/heads/main');remote=command(checkout,'git','rev-parse','FETCH_HEAD').decode().strip();command(checkout,'git','merge-base','--is-ancestor',commit,remote)
if set(command(checkout,'git','ls-tree','-r','--name-only',commit,'--',prefix).decode().splitlines())!=set(allow):raise ValueError('Git inventory')
if sorted(command(checkout,'git','diff-tree','--no-commit-id','--name-only','-r',commit).decode().splitlines())!=sorted(allow):raise ValueError('Git commit scope')
for name in allow:
 b=command(checkout,'git','show',commit+':'+name);local=(checkout/name).read_bytes();oid=command(checkout,'git','hash-object','--stdin',input_bytes=local).decode().strip();want=command(checkout,'git','rev-parse',commit+':'+name).decode().strip()
 if sha(checkout/name)!=hashlib.sha256(b).hexdigest() or oid!=want:raise ValueError('Git export hash '+name)
probe=supervisor5a.StrictProbe(ROOT,ROOT.parent);sample=probe.read()
if sample['alerts'] or sample['warnings'] or sample['monitor_count']!=1:raise RuntimeError('live resource protection cannot be confirmed')
common={'utc':datetime.now(timezone.utc).isoformat(),'original_design_sha256':sha(design),'original_science_sha256':sha(ROOT/'SCIENCE_COMPLETE.json'),'original_manifest_sha256':sha(ROOT/'CODE_MANIFEST.json'),'correction_protocol_sha256':sha(HERE/'PROTOCOL_CORRECTION.md'),'source_freeze_sha256':sha(HERE/'SOURCE_FROZEN_v2.json'),'publication_retry_freeze_sha256':sha(HERE/'PUBLICATION_RETRY_FROZEN.json'),'archive_sha256':archive['sha256'],'publication_commit':commit,'remote_head':remote,'guard_alerts':[],'live_process_identity_confirmed':True,'live_data_inspected':False}
correction={**common,'status':'pass_correction_acceptance','numerical_receipt_sha256':sha(HERE/'NUMERICAL_VERIFIED.json'),'report_receipt_sha256':sha(HERE/'REPORT_VERIFIED.json'),'archive_receipt_sha256':sha(HERE/'ARCHIVE_VERIFIED.json'),'publication_receipt_sha256':sha(HERE/'PUBLICATION_VERIFIED.json'),'source_files_checked':len(old),'science_dependencies_checked':len(science['files']),'remote_exports_checked':len(allow)}
inspection_result={**common,'status':'pass_inspection_amendment_acceptance','inspection_receipt_sha256':sha(HERE/'INSPECTION_VERIFIED.json'),'supported_command':'bash inspection/inspect.sh','original_command_status':'unavailable; amended by explicit user authorization','original_launcher_sha256':sha(ROOT/'phase5a_runner/launch.sh'),'individual_rows_published':False}
for name,value in (('CORRECTION_ACCEPTED.json',correction),('INSPECTION_ACCEPTED.json',inspection_result)):
 p=HERE/name
 with p.open('x') as out:json.dump(value,out,sort_keys=True,indent=2);out.write('\n');out.flush();os.fsync(out.fileno())
print(json.dumps({'status':'pass_local_amended_acceptance','publication_commit':commit,'remote_exports_checked':len(allow),'original_source_files':len(old),'original_science_files':len(science['files']),'live_process_identity_confirmed':True},sort_keys=True),flush=True)
