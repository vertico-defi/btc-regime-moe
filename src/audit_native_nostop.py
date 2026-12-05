"""Join original native no-stop account decisions that exactly match forecast origins."""
import argparse,json,sqlite3
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd
from study import load,features,STEP
from midpoint_analysis import fold_mask
from historical_targets import split_masks

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',default='..');p.add_argument('--out',default='runs/no_stop');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True);path=Path(a.root)/'studies/gate_archive_opportunities/work/full/study.sqlite';db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True);db.execute('pragma query_only=ON');start=pd.Timestamp('2024-10-01',tz='UTC').value;stop=pd.Timestamp('2026-07-01',tz='UTC').value
 rows=db.execute("select decision,status,pnl_usdt,details from account where scenario='primary' and side='long' and decision>=? and decision<? and decision%30000000000=0 order by decision",(start,stop)).fetchall();db.close();d,_=load(Namespace(root=a.root,labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));t=d.t.to_numpy('int64');x,v=features(d,336);mask,_=fold_mask(d,x,v);idx=pd.Index(t);r=[]
 for ns,status,pnl,details in rows:
  us=ns//1000;i=idx.get_indexer([us])[0]
  if i<0 or not mask[i]:continue
  q=json.loads(details);r.append({'t':us,'status':status,'pnl_usdt':pnl,'entry_ns':q.get('entry'),'trigger_ns':q.get('trigger'),'exit_ns':q.get('exit'),'worst_bps':q.get('worst_bps')})
 f=pd.DataFrame(r);f.to_parquet(out/'native_selected_matches.parquet',index=False);known=f.status.value_counts().to_dict() if len(f) else {};print(json.dumps({'grid_account_candidates':len(rows),'matched_input_origins':len(f),'statuses':known,'warning':'chronological one-account selected native entries; not an unbiased census, separate verification only'},indent=2));(out/'native-match-counts.json').write_text(json.dumps({'grid_account_candidates':len(rows),'matched_input_origins':len(f),'statuses':known,'warning':'chronological one-account selected entries; separate verification only'},indent=2))
if __name__=='__main__':main()
