"""Rehearse original and successor Git-export generation in a disposable copy.

Only already-generated sanitized reporting inputs and frozen source are copied;
no market observations, models, accounts or live files are opened. No network
or Git operations occur. The real production launcher is never modified.
"""
import hashlib,json,os,shutil,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT/'phase5a_runner/src')]
import publish5a,publish_candidate5a

FILES=('PROTOCOL.md','CODE_MANIFEST.json','DESIGN_FROZEN.json','SCIENCE_COMPLETE.json',
'ARCHIVE_VERIFIED.json','REPORT_VERIFIED.json','pilot/INTEGRATED_VERIFIED.json',
'review/REPORT.md','review/FEATURE_DICTIONARY.md','review/REPRODUCE.md',
'review/diagnostics/AGGREGATE.json','review/thesis/phase5a.tex',
'review/tables/linked_metrics.json','review/tables/annual_metrics.json',
'review/tables/intervals.json','review/tables/matrices.json','review/tables/descriptive.json')

def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 root_before=sha((ROOT/'phase5a_runner/launch.sh').read_bytes())
 with tempfile.TemporaryDirectory(prefix='phase5a-pub-fixture-') as td:
  fixture=Path(td)/ROOT.name;fixture.mkdir()
  for name in FILES:
   p=ROOT/name;q=fixture/name
   if p.is_symlink() or not p.is_file():raise ValueError('unsafe source '+name)
   q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
  shutil.copytree(ROOT/'phase5a_runner',fixture/'phase5a_runner',ignore=shutil.ignore_patterns('bin','__pycache__'))
  target=fixture/'inspection/successor/original_generation';target.parent.mkdir(parents=True);shutil.copytree(HERE/'original_generation',target)
  expected={};counts={}
  for stage in publish5a.STAGES:
   payload=publish5a.prepare(fixture,stage);expected[stage]=payload;counts[stage]=len(payload)
  launcher=fixture/'phase5a_runner/launch.sh';launcher.write_bytes((HERE/'launcher_candidate.sh').read_bytes())
  try:publish5a.prepare(fixture,'implementation')
  except ValueError as exc:
   if 'frozen implementation changed launch.sh' not in str(exc):raise
  else:raise AssertionError('original frozen launcher check did not fail')
  for stage in publish5a.STAGES:
   actual=publish_candidate5a.prepare(fixture,stage)
   if actual!=expected[stage]:raise AssertionError('export changed '+stage)
  old=target/'runner/launch.sh';os.chmod(old,0o600);old.write_bytes(old.read_bytes()+b'\n# tamper\n')
  try:publish_candidate5a.prepare(fixture,'implementation')
  except ValueError as exc:
   if 'frozen implementation changed launch.sh' not in str(exc):raise
  else:raise AssertionError('tampered original launcher was accepted')
 if sha((ROOT/'phase5a_runner/launch.sh').read_bytes())!=root_before:raise AssertionError('real launcher changed')
 result={'status':'pass_disposable_publication_rehearsal','network_used':False,'original_launcher_untouched':True,'stage_file_counts':counts,'byte_identical_before_and_after':True,'original_rejects_successor_launcher':True,'candidate_rejects_tampered_snapshot':True,'limitation':'This isolated rehearsal does not activate or verify the production successor.'}
 print(json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':main()
