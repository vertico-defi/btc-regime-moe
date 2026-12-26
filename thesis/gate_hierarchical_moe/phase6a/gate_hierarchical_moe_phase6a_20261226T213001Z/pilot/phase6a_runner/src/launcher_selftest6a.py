"""Harmless guarded worker proving detached launch and lock lifetime."""
import json,os,re,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));import guard_identity6a,store6a
if not guard_identity6a.guarded() or len(sys.argv)!=2 or not re.fullmatch(r'[0-9a-f]{24}',sys.argv[1]):raise RuntimeError('invalid guarded launcher probe')
folder=ROOT/'tmp/launcher_probes'/sys.argv[1];folder.mkdir(mode=0o700,parents=True,exist_ok=False);store6a.put_once(folder/'STARTED.json',store6a.encode({'status':'synthetic_launcher_probe_started','worker_pid':os.getpid(),'guard_pid':int(os.environ['PHASE6A_GUARD_PID']),'scope':'no market or model operations'}));time.sleep(15)
if not guard_identity6a.guarded():raise RuntimeError('guard lost during detached probe')
store6a.put_once(folder/'FINISHED.json',store6a.encode({'status':'synthetic_launcher_probe_finished','worker_pid':os.getpid(),'scope':'no market or model operations'}));print(json.dumps({'status':'synthetic_launcher_probe_finished','probe':sys.argv[1]}),flush=True)
