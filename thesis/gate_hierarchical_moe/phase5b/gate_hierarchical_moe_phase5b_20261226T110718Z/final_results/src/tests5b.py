"""Guard-owned synthetic mathematical tests."""
import os,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from context5b import Context
ctx=Context()
if not ctx.guard():raise RuntimeError('lost guard')
for test in ('test_models5b.py','test_evaluation5b.py','test_training5b.py','test_registry5b.py','test_replay5b.py','test_store5b.py','test_ranking5b.py','test_trade5b.py','test_diagnostics5b.py','test_scoring5b.py','test_streams5b.py','test_stageplan5b.py','test_receipt5b.py','test_account_stage5b.py','test_score_stage5b.py','test_analysis_stage5b.py','test_support5b.py','test_diagnostic_stage5b.py','test_imports5b.py','test_inspect_cli5b.py','test_offline5b.py','test_archive5b.py','test_publish5b.py','test_workflow_ref.py'):
 if not ctx.guard():raise RuntimeError('lost guard')
 p=subprocess.run([sys.executable,'-I','-B',str(HERE/test)],env=os.environ,timeout=300)
 if p.returncode:raise SystemExit(p.returncode)
delegate=dict(os.environ,PHASE5B_INSPECT_DELEGATE_PID=str(os.getpid()))
code='import sys;sys.path.insert(0,sys.argv[1]);from context5b import Context;assert Context().guard()'
p=subprocess.run([sys.executable,'-I','-B','-c',code,str(HERE)],env=delegate,pass_fds=(ctx.fd,),timeout=30)
if p.returncode:raise RuntimeError('delegated inspector guard identity failed')
p=subprocess.run(['bash',str(HERE.parent/'launch.sh'),'preflight'],env=delegate,pass_fds=(ctx.fd,),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
if p.returncode==0 or b'delegated guard is restricted' not in p.stderr:raise RuntimeError('delegated guard accepted a non-inspection command')
print('Phase 5B mathematical tests passed; end-to-end pipeline is not yet verified',flush=True)
