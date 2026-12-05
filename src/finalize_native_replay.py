"""Wait for the restore, then replay, aggregate, and optionally publish results."""
import argparse,json,subprocess,sys,time
from pathlib import Path
OUT=Path('runs/native_signal_compare')
def run(cmd):
 print('RUN',*cmd,flush=True);subprocess.run(cmd,check=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--wait',action='store_true');p.add_argument('--publish',action='store_true');p.add_argument('--expected-head');a=p.parse_args();status=OUT/'download-status.json'
 while not status.exists():
  if not a.wait:raise SystemExit('download not completed')
  time.sleep(20)
 r=json.loads(status.read_text());print('phase=restore_complete verified',sum(' verified ' in x for x in r),'of',len(r),'failures',[x for x in r if ' verified ' not in x],flush=True)
 run([sys.executable,'src/native_signal_compare.py','replay']);run([sys.executable,'src/summarize_native_replay.py'])
 if a.publish:
  head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();status=subprocess.check_output(['git','status','--porcelain'],text=True).splitlines();allowed={'?? reports/native-replay-comparison.json','?? reports/native-replay-comparison.md'}
  if (a.expected_head and head!=a.expected_head) or any(x not in allowed for x in status):raise SystemExit('publish skipped: unexpected changes in checkout')
  run(['git','add','reports/native-replay-comparison.json','reports/native-replay-comparison.md']);run(['git','commit','-m','Report native versus sampled opportunity replay']);run(['git','-c','credential.helper=','-c','credential.helper=!gh auth git-credential','push','origin','main']);head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();remote=subprocess.check_output(['git','-c','credential.helper=','-c','credential.helper=!gh auth git-credential','ls-remote','origin','refs/heads/main'],text=True).split()[0]
  if head!=remote:raise RuntimeError('remote main does not match published commit')
  print('phase=published_and_remote_verified',head,flush=True)
if __name__=='__main__':main()
