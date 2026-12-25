"""Probe original guard ownership from a read-only mount namespace; no data access."""
import json,sys,os
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'phase5a_runner/src'))
import guard4b as g
pid=int(os.environ.get('PHASE5A_GUARD_PID','0'));fd=int(os.environ.get('PHASE5A_LOCK_FD','-1'))
try:st=os.fstat(fd);fd_ok=True
except OSError:fd_ok=False
print(json.dumps({'pid':os.getpid(),'ppid':os.getppid(),'owner':pid,'parent_identity_visible':bool(g.identity(pid)),'self_identity_visible':bool(g.identity(os.getpid())),'lock_fd_open':fd_ok,'session_is_self':os.getsid(0)==os.getpid(),'group_is_self':os.getpgrp()==os.getpid()}),flush=True)
from worker5a import Context
ctx=Context();print(json.dumps({'status':'pass' if ctx.guard() else 'fail'}),flush=True)

sample=g.Probe(root,root.parent).read();print(json.dumps({'independent_alerts':sample.get('alerts',[]),'independent_warnings':sample.get('warnings',[]),'monitor_count':sample.get('monitor_count')}),flush=True)
if sample.get('alerts') or sample.get('warnings'):raise SystemExit(2)
