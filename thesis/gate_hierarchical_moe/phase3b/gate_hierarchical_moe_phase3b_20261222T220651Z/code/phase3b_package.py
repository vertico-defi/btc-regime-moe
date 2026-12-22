"""Atomic private archive and independent offline Phase 3B verification."""
import hashlib,json,os,shutil,stat,subprocess,sys,tempfile
from pathlib import Path,PurePosixPath
from zipfile import ZipFile,ZIP_DEFLATED
P=Path(__file__).resolve().parent.parent;P3A=P.parents[1]/'experiments/gate_hierarchical_moe_phase3a_20261221T222741Z';OUT=P/'review';NAME='phase3b_joint_moe_review_small.zip'
REQUIRED={'REPORT.md','results_section.tex','standalone.tex','standalone.pdf','annual_metrics.csv','linked_metrics.csv','annual_means.csv','linked_means.csv','daily_returns.csv.gz','mean_daily_equity.csv','paired.csv','paired_seed_year.csv','omission_sensitivities.csv','entry_groups.csv','forecast_scores.csv','reliability.csv','match_summary.csv','trade_matching.csv','historical_controls.csv','controls.csv','learning.csv','learning_histories.csv.gz','learning_history_summary.csv','omission_summary.csv','bank_loss.csv','context.csv','validation_winners.csv','diversity.csv','routing.csv','influence.csv','EVALUATION_COMMIT.json','pilot_check.json','production_complete.json'}
SHARED={'clock.py','training_data.py','mixture.py','fit_core.py','preflight.py','inputs_f_reference.py','label_scan.py','phase1_models_ref.py','engine.py','simulator.py','verify.py','forecast_scoring.py','diagnostics_phase3a.py','evaluation_labels.py'}
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def audit(path):
 with ZipFile(path) as z:
  info=z.infolist();names=[x.filename for x in info]
  if len(names)!=len(set(names)) or z.testzip() is not None:raise ValueError('duplicate ZIP member or CRC failure')
  for x in info:
   name=PurePosixPath(x.filename)
   if name.is_absolute() or '..' in name.parts or '\\' in x.filename or stat.S_ISLNK(x.external_attr>>16):raise ValueError('unsafe ZIP member')
  rows=json.loads(z.read('MANIFEST.json'))
  if len(rows)+1!=len(names) or set(names)-{'MANIFEST.json'}!={x['path'] for x in rows}:raise ValueError('manifest membership mismatch')
  if not {'review/'+x for x in REQUIRED}.issubset(names):raise ValueError('missing review members')
  for x in rows:
   b=z.read(x['path'])
   if len(b)!=x['bytes'] or hashlib.sha256(b).hexdigest()!=x['sha256']:raise ValueError('manifest mismatch '+x['path'])
 return len(rows)

def package():
 checks=json.loads((OUT/'EVALUATION_COMMIT.json').read_text());config=P/'CONFIG_FROZEN.json';cfg=json.loads(config.read_text())
 if checks.get('status')!='pass' or checks.get('config_sha256')!=sha(config) or any(checks.get(k)!=v for k,v in [('annual_accounts',81),('linked_accounts',27),('daily_rows',29592),('paired_rows',39)]):raise ValueError('evaluation incomplete')
 for name,h in checks['sha256'].items():
  if not (OUT/name).is_file() or sha(OUT/name)!=h:raise ValueError('evaluation artifact changed: '+name)
 for name,h in cfg['artifact_sha256'].items():
  if sha(P/name)!=h:raise ValueError('frozen config dependency changed: '+name)
 missing=sorted(x for x in REQUIRED-{'standalone.pdf','learning_histories.csv.gz'} if not (OUT/x).is_file())
 if missing:raise FileNotFoundError('missing review files '+str(missing))
 latex=shutil.which('pdflatex')
 if not latex:raise RuntimeError('pdflatex missing: thesis PDF required')
 with tempfile.TemporaryDirectory(prefix='p3b-latex-') as td:
  temp=Path(td);shutil.copytree(OUT/'figures',temp/'figures');shutil.copy2(OUT/'results_section.tex',temp/'results_section.tex');shutil.copy2(OUT/'standalone.tex',temp/'standalone.tex')
  for _ in range(2):
   proc=subprocess.run([latex,'-no-shell-escape','-interaction=nonstopmode','-halt-on-error','standalone.tex'],cwd=temp,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
   if proc.returncode:raise RuntimeError('LaTeX compilation failed: '+proc.stdout[-3000:])
  log=(temp/'standalone.log').read_text(errors='replace')
  if 'LaTeX Warning: There were undefined references' in log or 'Overfull \\hbox' in log:
   pos=log.find('Overfull \\hbox');raise ValueError('LaTeX unresolved references or overfull boxes: '+log[max(0,pos):pos+700])
  shutil.copy2(temp/'standalone.pdf',OUT/'standalone.pdf')
 (OUT/'OFFLINE_REVIEW.md').write_text('# Offline review\n\nFrom the extracted archive run `python code/phase3b_verify_review.py .`. The verifier needs NumPy and pandas, reads no market data, and performs no fitting. Full ledgers, arrays and optimizer checkpoints remain local. Archived status is a pre-packaging snapshot. Rebuild the PDF from `review/standalone.tex` with `pdflatex -no-shell-escape` twice in the review directory.\n')
 files=[]
 for name in ('PROTOCOL.md','AMENDMENTS.md','RUNBOOK.md','DESIGN_FROZEN.json','CONFIG_FROZEN.json','STATUS.md','status.json','run_phase3b.sh'):
  q=P/name
  if not q.is_file():raise FileNotFoundError(q)
  files.append((q,q.relative_to(P).as_posix()))
 for q in (P/'code').glob('*.py'):
  if q.is_file() and not q.is_symlink() and (q.name.startswith('phase3b_') or q.name.startswith('test_phase3b') or q.name in SHARED):files.append((q,q.relative_to(P).as_posix()))
 for folder in ('fits','calibration'):
  root=P/folder
  if root.exists():
   for q in root.rglob('*'):
    if q.is_file() and not q.is_symlink() and (q.suffix=='.json' or q.name=='selected.npz') and 'checkpoints' not in q.parts:files.append((q,q.relative_to(P).as_posix()))
 for q in OUT.iterdir():
  if q.is_file() and not q.is_symlink() and q.name!='first_divergence.csv' and (q.suffix in ('.csv','.json','.md','.tex','.pdf') or q.name.endswith('.csv.gz')):files.append((q,q.relative_to(P).as_posix()))
 for q in (OUT/'figures').glob('*.pdf'):files.append((q,q.relative_to(P).as_posix()))
 p3cfg=P3A/'CONFIG_FROZEN.json'
 if sha(p3cfg)!='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8':raise ValueError('starting configuration mismatch')
 inherited=json.loads(p3cfg.read_text())['artifact_sha256']
 for fold in (1,2,3):
  names=[f'models/fold{fold}_scaler.json']+[f'models/fold{fold}_seed{seed}/{name}/selected.npz' for seed in (42,43,44) for name in ('E1','E2','E3','E4','S')]
  for name in names:
   q=P3A/name
   if sha(q)!=inherited[name]:raise ValueError('starting tensor mismatch: '+name)
   files.append((q,'inherited/'+name))
 names=[n for _,n in files]
 if len(names)!=len(set(names)):raise ValueError('duplicate package source')
 records=[];tmp=P/(NAME+'.partial')
 with ZipFile(tmp,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
  for path,name in sorted(files,key=lambda x:x[1]):
   data=path.read_bytes();records.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()});z.writestr(name,data)
  z.writestr('MANIFEST.json',json.dumps(records,indent=2)+'\n')
 count=audit(tmp)
 with tempfile.TemporaryDirectory(prefix='phase3b-review-') as td:
  with ZipFile(tmp) as z:z.extractall(td)
  proc=subprocess.run([sys.executable,'-B',str(Path(td)/'code/phase3b_verify_review.py'),td],cwd=td,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=1800)
  if proc.returncode:raise RuntimeError('offline review verification failed: '+proc.stdout[-4000:])
  for _ in range(2):
   proc=subprocess.run([latex,'-no-shell-escape','-interaction=nonstopmode','-halt-on-error','standalone.tex'],cwd=Path(td)/'review',stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
   if proc.returncode:raise RuntimeError('extracted LaTeX build failed: '+proc.stdout[-3000:])
 if tmp.stat().st_size>=10*1024*1024:raise ValueError('review archive exceeds 10 MiB target')
 dest=P/NAME;os.replace(tmp,dest);receipt={'file':str(dest),'bytes':dest.stat().st_size,'sha256':sha(dest),'manifest_members':count,'crc':'pass','clean_extraction':'pass','offline_recomputation':'pass','latex':'pass','extracted_latex_rebuild':'pass','annual_accounts':81,'linked_accounts':27,'daily_rows':29592,'under_10_MiB':True}
 target=P/'ARCHIVE_VERIFIED.json';temp=target.with_suffix('.tmp');temp.write_text(json.dumps(receipt,indent=2)+'\n');os.replace(temp,target);return receipt
