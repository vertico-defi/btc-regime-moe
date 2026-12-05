"""Wait for all fits, recompute matched aggregates, and publish reviewed output."""
import argparse,json,subprocess,sys,time
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--wait',action='store_true');p.add_argument('--publish',action='store_true');p.add_argument('--expected-head');a=p.parse_args();root=Path('runs/neural_experts')
 while True:
  files=list(root.glob('20??-??-??_*_selection.json'))
  if len(files)==36:
   try:
    for f in files:json.loads(f.read_text())
    break
   except (ValueError,OSError):pass
  if not a.wait:raise SystemExit(f'fits incomplete: {len(files)}/36')
  time.sleep(20)
 print('phase=neural_expert_verification_and_aggregation',flush=True);subprocess.run([sys.executable,'src/summarize_neural_experts.py'],check=True)
 if a.publish:
  head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();status=subprocess.check_output(['git','status','--porcelain'],text=True).splitlines();allowed={'?? reports/neural-experts.json','?? reports/neural-experts.md'}
  if (a.expected_head and head!=a.expected_head) or any(x not in allowed for x in status):raise SystemExit('publish skipped: unexpected checkout changes')
  subprocess.run(['git','add','reports/neural-experts.json','reports/neural-experts.md'],check=True);subprocess.run(['git','commit','-m','Report matched neural-expert forecasting experiment'],check=True);subprocess.run(['git','-c','credential.helper=','-c','credential.helper=!gh auth git-credential','push','origin','main'],check=True);head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();remote=subprocess.check_output(['git','-c','credential.helper=','-c','credential.helper=!gh auth git-credential','ls-remote','origin','refs/heads/main'],text=True).split()[0]
  if head!=remote:raise RuntimeError('remote does not match local commit')
  print('phase=neural_experts_published_and_verified',head,flush=True)
if __name__=='__main__':main()
