"""Reuse verified 60-second neural forecasts after an exact fold-mask audit."""
import json
from pathlib import Path
import pandas as pd
from midpoint_horizons import FOLDS
root=Path('runs/midpoint_horizons');reference=Path('runs/neural_experts');audit=(root/'reuse-audit.log').read_text();expected=['(681615, 681615, 0), (85053, 85053, 0), (262303, 262303, 0)','(943023, 943023, 0), (85950, 85950, 0), (261416, 261416, 0)','(1205425, 1205425, 0), (84966, 84966, 0), (255280, 255280, 0)','(1460617, 1460617, 0), (85056, 85056, 0), (259174, 259174, 0)'];assert all(x in audit for x in expected),'exact split-mask audit missing or differs';manifest=json.loads((root/'h30_2025-07-01_11_two_selection.json').read_text())['manifest']
for fold,_ in FOLDS:
 for seed in (11,23,37):
  for name in ('two','single'):
   old=reference/f'{fold}_{seed}_{name}';sel=json.loads(Path(str(old)+'_selection.json').read_text());df=pd.read_parquet(str(old)+'_forecasts.parquet',columns=['t','actual_change','current_prediction']);assert len(df)==sel['n'];dst=root/f'h60_{fold}_{seed}_{name}';out=df.rename(columns={'current_prediction':'prediction_change'});tmp=Path(str(dst)+'_forecasts.tmp');out.to_parquet(tmp,index=False);tmp.replace(Path(str(dst)+'_forecasts.parquet'));s={'horizon_seconds':60,'fold':fold,'seed':seed,'model':name,'lr':sel['lr'],'selected_epoch':sel['selected_epoch'],'validation_mae':sel['validation_mae'],'n':sel['n'],'manifest':manifest,'reused_original_manifest':sel['manifest'],'source_checkpoint':str(old)+f"_{sel['lr']}_best.pt",'reuse_audit':'exact equality of training, validation, evaluation masks for every fold'};Path(str(dst)+'_selection.json').write_text(json.dumps(s,indent=2)+'\n');print('reused 60s',fold,seed,name,flush=True)
