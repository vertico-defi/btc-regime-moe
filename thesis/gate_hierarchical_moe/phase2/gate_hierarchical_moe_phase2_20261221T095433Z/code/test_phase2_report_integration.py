import json,shutil,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np,pandas as pd
import phase2_report as report
class ReportIntegrationTest(unittest.TestCase):
 def test_synthetic_standalone(self):
  arms=('T','M','F','K','A','N','A0','N0','U');seeds=(42,43,44)
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'clock_verification.json').write_text(json.dumps({'records':[{'fold':f,'seed':42,'B_min':.1} for f in (1,2,3)]}));(p/'evaluation_checks.json').write_text(json.dumps({'status':'pass','annual_accounts':81,'daily_rows':29592}));pd.DataFrame([{'arm':a} for f in (1,2,3) for s in seeds for a in arms]).to_csv(p/'annual_metrics.csv',index=False);pd.DataFrame([{'arm':a} for s in seeds for a in arms]).to_csv(p/'linked_metrics.csv',index=False);pd.DataFrame([{'arm':a,'gross_return':.01,'sharpe':1.,'max_drawdown_fine':.1,'max_drawdown_daily':.08,'turnover':5} for a in arms]).to_csv(p/'linked_means.csv',index=False)
   contrasts=['N-A','N-N0','A-A0','N0-A0','interaction','N-K','N-F','N-T','N-M','N-U','K-F'];pd.DataFrame([{'contrast':c,'block_days':7,'estimate':0.,'lower':-.1,'upper':.1,'valid_draws':5000,'undefined_draws':0} for c in contrasts]).to_csv(p/'paired.csv',index=False);pd.DataFrame([{'period':period,'seed':seed,'contrast':'N-A','estimate':.1} for period in ('2023','2024','2025','linked') for seed in ('42','43','44','mean')]+[{'period':f'exclude_{y}','seed':'mean','contrast':'N-A','estimate':.1} for y in (2023,2024,2025)]).to_csv(p/'paired_seed_year.csv',index=False);pd.DataFrame([{'day':19000+i,'N_minus_A_without_day':.01} for i in range(10)]).to_csv(p/'single_day_influence.csv',index=False)
   pd.DataFrame([{'group':-1,'arm':a,'hit_log_growth':.01,'timeout_log_growth':-.005,'gap_log_growth':0} for a in arms for _ in range(9)]).to_csv(p/'entry_groups.csv',index=False);pd.DataFrame([{'contrast':c,'common':1,'left_only':0,'right_only':0,'log_difference':0.} for c in ('N-A','N-N0') for _ in range(9)]).to_csv(p/'match_summary.csv',index=False);pd.DataFrame([{'subset':'filled','opposite_trend_fills':0}]).to_csv(p/'gate_support.csv',index=False)
   pd.DataFrame([{'day':d,'arm':a,'seed':s,'return':.0001} for a in arms for s in seeds for d in range(1096)]).to_csv(p/'daily_returns.csv.gz',index=False,compression='gzip');pd.DataFrame([{'arm':a,'mode':m,'subset':sub,'hits':10,'observed':20,'direction_log_loss':.7,'joint_log_loss':.8,'non_tie':8,'tp':4,'fp':1,'fn':1,'tn':2,'selective_calls':4,'direction_brier':.2} for a in arms for m in ('raw','C_calibrated_score_only') for sub in ('all','B_pass') for _ in range(9)]).to_csv(p/'forecast_scores.csv',index=False);pd.DataFrame([{'probe':name,'hits':10,'direction_log_loss':.7} for name in ('M','old_negative_Z','active_J') for _ in range(3)]).to_csv(p/'forecast_probes.csv',index=False)
   with patch.object(report,'OUT',p):report.write()
   self.assertTrue((p/'REPORT.md').is_file());self.assertIn('zero in all three folds',(p/'results_section.tex').read_text())
   if shutil.which('pdflatex'):
    r=subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','standalone.tex'],cwd=p,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=60);self.assertEqual(r.returncode,0,r.stdout[-3000:])
if __name__=='__main__':unittest.main()
