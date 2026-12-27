"""Exercise the actual capacity audit scripts in an isolated synthetic workspace."""
import hashlib,json,os,shutil,subprocess,sys,unittest,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
class Tests(unittest.TestCase):
 def test_full_metadata_arithmetic_chain(self):
  base=ROOT/'tmp/synthetic'/('capacity_audit_'+uuid.uuid4().hex);src=base/'src';logs=base/'logs';pilot=base/'pilot';src.mkdir(parents=True);logs.mkdir();pilot.mkdir();(base/'SYNTHETIC_ONLY.txt').write_text('Synthetic fixture; no real baseline or launch authorization.\n')
  for name in ('storage_baseline.py','storage_baseline_long.py','storage_allowance.py','capacity_policy_candidate.py','audit_long_capacity.py','recheck_capacity_independent.py','prepare_capacity_candidate.py'):shutil.copyfile(HERE/name,src/name)
  for suffix,duration in (('',1800),('_long',7200)):
   rows=[]
   for t in range(0,duration+1,30):rows.append({'elapsed_seconds':float(t),'free_bytes':60*1024**3-704*t,'five_workspace_allocated_bytes':128*t,'legacy_journal_allocated_bytes':{'paper.sqlite3':64*t,'paper.sqlite3-wal':0,'paper.sqlite3-shm':0}})
   log=logs/('fixture'+suffix+'.jsonl');log.write_text(''.join(json.dumps(x)+'\n' for x in rows));script=src/('storage_baseline'+suffix+'.py');receipt={'status':'pass_metadata_baseline_not_pilot_authorization','duration_seconds':float(duration),'samples':len(rows),'free_first':rows[0]['free_bytes'],'free_last':rows[-1]['free_bytes'],'workspace_net_bytes':128*duration,'legacy_journal_net_bytes':64*duration,'unexplained_net_bytes':512*duration,'log':str(log),'source_sha256':hashlib.sha256(script.read_bytes()).hexdigest()};(base/('storage_baseline'+suffix+'_receipt.json')).write_text(json.dumps(receipt))
  (pilot/'supervisor.json').write_text(json.dumps({'required_free_bytes':0}));(base/'space_budget.json').write_text(json.dumps({'reserve_bytes':14*1024**3}));(base/'five_stress_receipt.json').write_text(json.dumps({'peak_sampled_file_sizes_bytes':{'paper.sqlite3-wal':4096}}))
  for name in ('audit_long_capacity.py','recheck_capacity_independent.py','prepare_capacity_candidate.py'):
   run=subprocess.run([sys.executable,'-I','-B',str(src/name)],cwd=base,capture_output=True,text=True,timeout=20)
   self.assertEqual(run.returncode,0,run.stderr)
  result=json.loads((base/'capacity_policy_candidate_receipt.json').read_text());self.assertEqual(result['status'],'candidate_only_not_installed_not_launch_authorization');self.assertEqual(result['budget']['required_bytes'],22*1024**3+512*1024**2)
if __name__=='__main__':unittest.main()
