"""Read-only keyed parity of authenticated pre-2026 archived reference traces."""
import json,os,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];EX=ROOT.parent;sys.path.insert(0,str(ROOT/'phase4a_runner/src'))
from feature_stage4a import sha
from replay_stage4a import prior_control

def require(ok,msg):
 if not ok:raise ValueError(msg)

def main():
 require(os.environ.get('PHASE4A_GUARD_PID'),'guard required');a=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z';cfg=a/'CONFIG_FROZEN.json';require(sha(cfg)=='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8','reference config');hashes=json.loads(cfg.read_text())['artifact_sha256'];records=[]
 for fold in (1,2,3):
  for seed in (42,43,44):
   name=f'data/fold{fold}_seed{seed}_E.npz';src=a/name;require(sha(src)==hashes[name],'reference forecast integrity')
   with np.load(src,allow_pickle=False) as z:
    t=z['timestamp'];require(int(t[-1])<1767225600000,'reserved timestamp');b=z['B'];group=z['group']
    for arm in ('F','A','N'):
     for screen in ('native','p20'):
      folder=prior_control(fold,seed,arm,screen);cm=json.loads((folder/'COMMIT.json').read_text());complete=folder/'COMPLETE.json';require(sha(complete)==cm['account_sha256'],'reference account integrity');acct=json.loads(complete.read_text());trace=folder/'decision_trace.npz';require(sha(trace)==acct['trace_sha256'],'reference trace integrity')
      with np.load(trace,allow_pickle=False) as q:
       tt=q['timestamp'];require(len(tt)==len(t) and int(tt[-1])<1767225600000,'trace clock');pairs=(('timestamp',t),('B',b),('group',group),('direction',z['p_'+arm]));failed=[k for k,v in pairs if not np.array_equal(q[k],v)];require(not failed,'trace mismatch '+str(failed))
      records.append({'fold':fold,'seed':seed,'arm':arm,'screen':screen,'rows':len(t),'source':str(folder.relative_to(EX)),'trace_sha256':sha(trace),'exact_fields':['timestamp','B','group','direction']});print(json.dumps({'phase':'historical_reference_trace','checked':len(records),'fold':fold,'seed':seed,'policy':arm+'|'+screen}),flush=True)
 require(len(records)==54,'reference registry');target=ROOT/'diagnostics/x0_parity/reference_traces.json';tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps({'status':'pass','scope':'authenticated archived reference trace fields; no outcomes or new replay','records':records},sort_keys=True,indent=2)+'\n');os.replace(tmp,target)
if __name__=='__main__':main()
