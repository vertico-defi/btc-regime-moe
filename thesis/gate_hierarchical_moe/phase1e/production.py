"""Run all locked Phase 1E accounts sequentially and package results."""
from pathlib import Path
import json,os,time,resource
from replay_stage import run_path,ARMS
P=Path(__file__).resolve().parent

def main():
 start=time.monotonic();done=0;durations=[]
 for fold in (1,2,3):
  for seed in (42,43,44):
   for mode in ('calibrated','raw'):
    for arm in ARMS:
     p=P/f'runs/fold{fold}_seed{seed}/{mode}_{arm}/COMPLETE.json';cached=p.exists();r=run_path(fold,seed,arm,mode);done+=1;durations.append(r['elapsed_seconds']);eta=sum(durations)/len(durations)*(90-done);status={'phase':'replaying','completed_paths':done,'expected_paths':90,'fold':fold,'seed':seed,'mode':mode,'arm':arm,'most_recent_cached':cached,'last_path_seconds':r['elapsed_seconds'],'estimated_remaining_seconds_from_mean':eta,'elapsed_session_seconds':time.monotonic()-start,'rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss};tmp=P/'status.tmp';tmp.write_text(json.dumps(status,indent=2));os.replace(tmp,P/'status.json');print('PROGRESS',json.dumps(status),flush=True)
 print('ALL_PATHS_COMPLETE',flush=True)
 import report;report.main()
 print('REPORT_COMPLETE',flush=True)
 import finalize
 print('PACKAGING_COMPLETE',flush=True)
if __name__=='__main__':main()
