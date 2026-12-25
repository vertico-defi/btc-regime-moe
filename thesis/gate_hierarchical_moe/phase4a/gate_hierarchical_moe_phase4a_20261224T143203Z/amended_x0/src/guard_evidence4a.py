"""Capture final guard provenance using only permitted operational metadata."""
import hashlib,json,os,time,uuid
from datetime import datetime,timezone
from pathlib import Path
import guard4a
from feature_stage4a import atomic,sha

def capture(root,ex):
 root=Path(root).resolve();supervisor=int(os.environ.get('PHASE4A_GUARD_PID','0'));worker=os.getpid()
 if supervisor<=0 or os.getppid()!=supervisor:raise RuntimeError('final guard supervisor identity mismatch')
 parent=guard4a.identity(supervisor);child=guard4a.identity(worker)
 if not parent or not child or child['parent']!=supervisor or child['group']!=worker or child['session']!=worker:raise RuntimeError('final guard process ownership mismatch')
 path=root/'operational.json';log=root/'logs/health.jsonl'
 if path.is_symlink() or log.is_symlink() or not path.is_file() or not log.is_file():raise ValueError('final guard telemetry missing')
 op=json.loads(path.read_text());age=time.time()-datetime.fromisoformat(op['utc']).timestamp()
 if not 0<=age<=30 or op.get('state')!='running' or (op.get('supervisor_pid'),op.get('supervisor_start_ticks'))!=(supervisor,parent['ticks']) or (op.get('worker_pid'),op.get('worker_start_ticks'))!=(worker,child['ticks']):raise ValueError('stale or different guard telemetry')
 if op['sample'].get('alerts'):raise ValueError('guard telemetry reports unresolved alerts')
 raw=log.read_bytes();lines=raw.splitlines();matches=[]
 for line in lines:
  item=json.loads(line)
  if item.get('supervisor_pid')==supervisor and item.get('supervisor_start_ticks')==parent['ticks']:
   matches.append(item)
 if not matches or not any(x.get('worker_pid')==worker and x.get('worker_start_ticks')==child['ticks'] for x in matches):raise ValueError('guard health history lacks worker identity')
 sample=guard4a.Probe(root,ex).read()
 if sample.get('alerts') or sample.get('monitor_count')!=1 or not sample.get('monitor_pid'):raise ValueError('final operational protection check failed')
 previous=op['sample'].get('swap_pages');current=sample.get('swap_pages')
 if previous is None or current is None or tuple(previous)!=tuple(current):raise ValueError('swap activity or unavailable counters during final guard check')
 payload={'status':'pass','scope':'OS identity, resource counters and heartbeat stat only; live feed and portfolios not inspected','utc':datetime.now(timezone.utc).isoformat(),'supervisor_pid':supervisor,'supervisor_start_ticks':parent['ticks'],'worker_pid':worker,'worker_start_ticks':child['ticks'],'last_guard_record_utc':op['utc'],'last_guard_record_age_seconds':age,'pause_count':op.get('pauses'),'health_prefix_bytes':len(raw),'health_prefix_sha256':hashlib.sha256(raw).hexdigest(),'matching_health_records':len(matches),'health_state_counts':{state:sum(x.get('state')==state for x in matches) for state in ('running','paused','waiting')},'sample':sample}
 name='guard_final_'+uuid.uuid4().hex+'.json';atomic(name,payload);return {'path':name,'sha256':sha(root/name)}
