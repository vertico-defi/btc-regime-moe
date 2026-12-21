"""Recompute predictive metrics for saved E predictions, with boundary sensitivity."""
from pathlib import Path
import json,numpy as np,pandas as pd
from sklearn.metrics import average_precision_score,accuracy_score,precision_score,recall_score,f1_score,balanced_accuracy_score
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe';out=[]
for fold in (1,2,3):
 for seed in (42,43,44):
  base=B/f'runs/phase1/fold{fold}_seed{seed}';pred=np.load(base/'predictions_e.npz');lab=np.load(P/f'results/outcomes/fold{fold}_seed{seed}.npz');assert np.array_equal(pred['timestamp'],lab['timestamp']);cut=json.loads((base/'transforms.json').read_text())['training_hit_prevalence'];labels=lab['outcome'];observed=lab['label_observed'];hit=(labels==1)|(labels==2)
  for bounded in (False,True):
   use=observed&(lab['strict_bounded'] if bounded else True);y=hit[use].astype(int)
   for mode in ('raw','calibrated'):
    p=pred['b'] if mode=='raw' else pred['calibrated_b'];ds=pred['directions'] if mode=='raw' else pred['calibrated_directions'];pb=p[use];binary=pb>=cut
    for arm in range(7):
     direction=ds[:,arm];dirprob=direction[use&hit];dy=(labels[use&hit]==1).astype(int);dp=dirprob>=.5;class_index=np.where(labels[use]==1,0,np.where(labels[use]==2,1,2));joint=np.column_stack([pb*direction[use],pb*(1-direction[use]),1-pb]);r={'fold':fold,'seed':seed,'arm':arm+1,'replay':mode,'strict_bounded':bounded,'observed':int(use.sum()),'censored':int((~observed).sum()),'hits':int(y.sum()),'hit_prevalence':float(y.mean()),'breakout_accuracy':float(accuracy_score(y,binary)),'breakout_precision':float(precision_score(y,binary,zero_division=0)),'breakout_recall':float(recall_score(y,binary,zero_division=0)),'breakout_f1':float(f1_score(y,binary,zero_division=0)),'breakout_ap':float(average_precision_score(y,pb)),'conditional_direction_accuracy':float(accuracy_score(dy,dp)),'conditional_direction_balanced_accuracy':float(balanced_accuracy_score(dy,dp)),'conditional_direction_log_loss':float(-np.mean(dy*np.log(np.clip(dirprob,1e-12,1))+(1-dy)*np.log(np.clip(1-dirprob,1e-12,1)))),'joint_log_loss':float(-np.log(np.clip(joint[np.arange(len(y)),class_index],1e-12,1)).mean()),'joint_brier':float(((joint-np.eye(3)[class_index])**2).sum(1).mean())};out.append(r)
  print('PREDICTIVE_DONE',fold,seed,flush=True)
pd.DataFrame(out).to_csv(P/'results/phase1_predictive_audit.csv',index=False);print('PREDICTIVE_ROWS',len(out),flush=True)
