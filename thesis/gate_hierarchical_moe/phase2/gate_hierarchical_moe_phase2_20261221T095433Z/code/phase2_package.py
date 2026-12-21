"""Compile, package and independently verify the complete Phase 2 review."""
import hashlib,json,os,shutil,stat,subprocess,sys,tempfile
from pathlib import Path,PurePosixPath
from zipfile import ZipFile,ZIP_DEFLATED
import pandas as pd
P=Path(__file__).resolve().parent.parent;OUT=P/'review';NAME='phase2_strategy_gate_review_small.zip'
REQUIRED={'REPORT.md','results_section.tex','standalone.tex','annual_metrics.csv','linked_metrics.csv','annual_means.csv','linked_means.csv','daily_returns.csv.gz','paired.csv','paired_seed_year.csv','single_day_influence.csv','entry_groups.csv','forecast_scores.csv','forecast_probes.csv','reliability.csv','match_summary.csv','trade_matching.csv','gate_support.csv','pilot_check.json','production_complete.json','evaluation_checks.json','TRAINING_REVIEW.md','test.log'}
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def audit(path):
 with ZipFile(path) as z:
  info=z.infolist();names=[x.filename for x in info]
  if len(names)!=len(set(names)) or z.testzip() is not None:raise ValueError('ZIP duplicate or CRC failure')
  for x in info:
   if PurePosixPath(x.filename).is_absolute() or '..' in PurePosixPath(x.filename).parts or stat.S_ISLNK(x.external_attr>>16):raise ValueError('unsafe ZIP member')
  rows=json.loads(z.read('MANIFEST.json'));assert len(rows)+1==len(names) and set(names)-{'MANIFEST.json'}=={x['path'] for x in rows}
  for x in rows:
   data=z.read(x['path']);assert len(data)==x['bytes'] and hashlib.sha256(data).hexdigest()==x['sha256'],x['path']
  assert {'review/'+x for x in REQUIRED}<=set(names)
 return len(rows)
def package():
 checks=json.loads((OUT/'evaluation_checks.json').read_text());assert checks['status']=='pass' and checks['annual_accounts']==81 and checks['linked_accounts']==27 and checks['daily_rows']==29592;missing=[x for x in REQUIRED if not (OUT/x).is_file()]
 if missing:raise FileNotFoundError('missing review files '+str(missing))
 tex=shutil.which('pdflatex');compile_status='unavailable: pdflatex not found'
 if tex:
  for _ in range(2):
   r=subprocess.run([tex,'-no-shell-escape','-interaction=nonstopmode','-halt-on-error','standalone.tex'],cwd=OUT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
   if r.returncode:raise RuntimeError('LaTeX compile failed: '+r.stdout[-2000:])
  compile_status='pass'
 (OUT/'OFFLINE_REVIEW.md').write_text('# Offline review\n\nThe archive is a compact review, not a full replay environment. Offline paired recomputation requires Python, NumPy and pandas and reads only `review/daily_returns.csv.gz`: run `python code/paired_phase2.py review/daily_returns.csv.gz check/`. Full reproduction additionally requires the original frozen local inputs, source grid and verified software environment. Per-origin arrays, raw quotes, full ledgers and resumable binary checkpoints remain local.\n\nLaTeX compilation: '+compile_status+'.\n')
 files=[]
 for name in ('PROTOCOL.md','CONTINUATION.md','AMENDMENTS.md','RUNBOOK.md','HEAD_FIT_CONFIG.json','FORECAST_CONFIG.json','GATE_FIT_CONFIG.json','C_CALIBRATION_CONFIG.json','E_STREAM_CONFIG.json','CONFIG_FROZEN.json','ENVIRONMENT.json','STATUS.md','run_phase2_remaining.sh','events.jsonl','status.json'):
  p=P/name
  if not p.is_file():raise FileNotFoundError(p)
  files.append(p)
 for folder,allowed in (('code',{'.py'}),('heads',{'.json'}),('gates',{'.json'}),('calibration',{'.json'})):
  files.extend(x for x in (P/folder).iterdir() if x.is_file() and not x.is_symlink() and x.suffix in allowed)
 for x in OUT.iterdir():
  if x.is_file() and not x.is_symlink() and (x.suffix in ('.csv','.json','.md','.tex','.pdf','.log') or x.name.endswith('.csv.gz')):files.append(x)
 assert len({str(x.relative_to(P)) for x in files})==len(files)
 dest=P/NAME;tmp=P/(NAME+'.partial');records=[]
 with ZipFile(tmp,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
  for f in sorted(files):
   name=f.relative_to(P).as_posix();data=f.read_bytes();records.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()});z.writestr(name,data)
  z.writestr('MANIFEST.json',json.dumps(records,indent=2))
 members=audit(tmp)
 with tempfile.TemporaryDirectory(prefix='phase2-offline-') as td:
  destdir=Path(td)
  with ZipFile(tmp) as z:z.extractall(destdir)
  assert sha(destdir/'code/paired_phase2.py')==sha(P/'code/paired_phase2.py')
  subprocess.run([sys.executable,'-B',str(destdir/'code/paired_phase2.py'),str(destdir/'review/daily_returns.csv.gz'),str(destdir/'independent')],cwd=destdir,check=True,stdout=subprocess.DEVNULL)
  for name in ('paired.csv','paired_seed_year.csv','single_day_influence.csv'):
   left=pd.read_csv(destdir/'review'/name,float_precision='round_trip');right=pd.read_csv(destdir/'independent'/name,float_precision='round_trip');pd.testing.assert_frame_equal(left,right,check_exact=False,atol=1e-10,rtol=0)
 os.replace(tmp,dest);receipt={'file':str(dest),'bytes':dest.stat().st_size,'sha256':sha(dest),'manifest_members':members,'crc':'pass','clean_extraction':'pass','offline_recomputation':'pass','latex':compile_status,'annual_accounts':81,'linked_accounts':27,'daily_rows':29592,'under_10_MiB':dest.stat().st_size<10*1024*1024};tmp=P/'ARCHIVE_VERIFIED.tmp';tmp.write_text(json.dumps(receipt,indent=2)+'\n');os.replace(tmp,P/'ARCHIVE_VERIFIED.json');return receipt
