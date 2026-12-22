"""Independently publish verified aggregate tables omitted by the frozen exporter.

This never initiates fitting, replay or evaluation. It waits for the experiment's
archive and terminal publication attempt, then retries a separately scoped Git
export. Scientific files and the frozen implementation remain unchanged.
"""
import hashlib,json,os,sys,time,traceback
from pathlib import Path
from zipfile import ZipFile

P=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(P/'code'))
import phase3a_package
import phase3a_publication_supplement as supplement

FILES=('REPORT.md','results_section.tex','standalone.tex','EVALUATION_COMMIT.json','annual_metrics.csv','linked_metrics.csv','annual_means.csv','linked_means.csv','paired.csv','paired_seed_year.csv','forecast_scores.csv','reliability.csv','entry_groups.csv','trade_matching.csv','match_summary.csv','routing.csv','diversity.csv','influence.csv','context.csv','historical_controls.csv','U_reproduction.csv')

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()

def atomic(path,obj):
 tmp=path.with_name(path.name+'.tmp');tmp.write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n');os.replace(tmp,path)

def verify_repair():
 expected={'repairs/phase3a_publication_supplement.py','repairs/phase3a_publication_watcher.py','repairs/test_publication_supplement.py'};records={}
 for line in (P/'repairs/PUBLICATION_REPAIR_SHA256.txt').read_text().splitlines():
  digest,name=line.split(None,1);records[name.strip()]=digest
 if set(records)!=expected or any(sha(P/name)!=digest for name,digest in records.items()):raise ValueError('publication repair source digest mismatch')

def verify_inputs():
 archive=P/'phase3a_four_expert_review_small.zip';r=json.loads((P/'ARCHIVE_VERIFIED.json').read_text());evaluation=json.loads((P/'review/EVALUATION_COMMIT.json').read_text())
 if r.get('sha256')!=sha(archive) or r.get('crc')!='pass' or r.get('clean_extraction')!='pass' or r.get('offline_recomputation')!='pass':raise ValueError('verified archive receipt mismatch')
 if evaluation.get('status')!='pass' or evaluation.get('config_sha256')!=sha(P/'CONFIG_FROZEN.json'):raise ValueError('evaluation receipt or configuration mismatch')
 phase3a_package.audit(archive)
 with ZipFile(archive) as z: manifest={x['path']:x['sha256'] for x in json.loads(z.read('MANIFEST.json'))}
 for name in FILES:
  path=P/'review'/name;key='review/'+name
  if not path.is_file() or manifest.get(key)!=sha(path):raise ValueError('aggregate absent or differs from verified archive: '+name)
  if name in evaluation['sha256'] and evaluation['sha256'][name]!=sha(path):raise ValueError('aggregate differs from evaluation receipt: '+name)
 return r['sha256']

def run():
 target=P/'PUBLICATION_SUPPLEMENT_STATUS.json'
 while True:
  try:
   marker=P/'github_final_results_status.json';status=P/'status.json'
   if not marker.exists() or not (P/'ARCHIVE_VERIFIED.json').exists() or not status.exists():time.sleep(30);continue
   phase=json.loads(status.read_text()).get('phase','')
   if phase not in ('PHASE3A_COMPLETE','PHASE3A_SCIENCE_COMPLETE_GITHUB_PENDING'):time.sleep(30);continue
   if phase=='PHASE3A_COMPLETE':
    pending=json.loads(status.read_text());pending['phase']='PHASE3A_SCIENCE_COMPLETE_GITHUB_PENDING';pending['github_supplement']={'status':'pending','reason':'additional verified aggregate tables are awaiting publication'};atomic(status,pending)
   verify_repair();digest=verify_inputs();result=supplement.publish('final_results_complete')
   if result.get('status') not in ('published','unchanged'):
    atomic(target,{'status':'pending','archive_sha256':digest,'publication':result});time.sleep(60);continue
   atomic(target,{'status':'published','archive_sha256':digest,'publication':result,'aggregate_files':list(FILES),'note':'Independent scoped publication supplement; no scientific stages were run.'})
   final=json.loads(status.read_text());final['phase']='PHASE3A_COMPLETE';final['github_supplement']=result;atomic(status,final)
   print('FINAL_AGGREGATE_PUBLICATION_VERIFIED',result.get('commit'),flush=True);return
  except Exception as e:
   atomic(target,{'status':'pending','reason':str(e).replace(str(Path.home()),'<HOME>')[:1000]});print('PUBLICATION_SUPPLEMENT_RETRY',type(e).__name__,str(e)[:500],flush=True);time.sleep(60)

if __name__=='__main__':run()
