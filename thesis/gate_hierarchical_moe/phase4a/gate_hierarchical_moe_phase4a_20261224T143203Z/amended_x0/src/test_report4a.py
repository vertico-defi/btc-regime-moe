import json,os,shutil,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from registry4a import CONDITIONS,ARMS,SCREENS,contrasts
import report4a as report
import feature_stage4a as fs

def diagnostics_fixture(fold,seed):
 policies=[(c,a,s) for c in CONDITIONS for a in ARMS for s in SCREENS]
 gating=[{'condition':c,'arm':a,'mean_weights':[.25]*4,'mean_entropy':1.38,'mean_effective_experts':4.,'mean_max_weight':.25} for c in CONDITIONS for a in ARMS]
 trades=[{'condition':c,'arm':a,'screen':s,'fills':10,'breakout_passes':100,'exposure_fraction':.1,'exits':{k:{'log_wealth':.01} for k in ('hit','timeout','gap')}} for c,a,s in policies]
 diversity=[{'condition':c,'expert_i':i,'expert_j':j,'forecast_correlation':.5,'residual_correlation':.2,'direction_disagreement':.1} for c in CONDITIONS for i in range(1,5) for j in range(i+1,5)]
 pairs=[(('X1','N'),('X2','N')),(('X1','A'),('X2','A')),(('X2','N'),('X2','A')),(('X3','N'),('X3','A')),(('X3','N'),('X2','N'))]
 matching=[{'left':'|'.join((*a,s)),'right':'|'.join((*b,s)),'common':5,'left_only':2,'right_only':2,'opposite':1,'left_replacements_while_right_occupied_or_pending':1} for a,b in pairs for s in SCREENS]
 reliability=[{'condition':c,'arm':'N','screen':'p20','version':'raw','kind':'direction','bin':i,'count':10,'mean_probability':(i+.5)/10,'observed_fraction':(i+.5)/10} for c in CONDITIONS for i in range(10)]
 prediction=[{'condition':c,'arm':a,'screen':s,'version':'raw','direction_log_loss':.5,'direction_brier':.2,'joint_log_loss':.7,'joint_brier':.3} for c,a,s in policies]
 return {'fold':fold,'seed':seed,'E_scored_after_account_verification':True,'gating':gating,'trade_summary':trades,'diversity':diversity,'matching':matching,'reliability':reliability,'prediction':prediction}

def extra_fixture(root):
 (root/'feature_summary.json').write_text(json.dumps({'fold_common_counts':{str(f):{k:100 for k in ('A','B','C','E')} for f in (1,2,3)}}))
 (root/'supervised_support.json').write_text(json.dumps({'records':[{'fold':f,'common_training_support':{k:{'hits':100} for k in ('A_fit','A_validation','B_fit','B_validation','C')}} for f in (1,2,3)]}))
 feat={'status':'pass','features':[{'year':year,'feature':('u'+str(i+1) if i<8 else 'l'+str(i-7)),'q50':.1} for year in (2022,2023,2024,2025) for i in range(16)]}
 path=root/'review/diagnostics/feature_diagnostics.json';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(feat));other=path.parent/'model_diagnostics.json';other.write_text(json.dumps({'status':'pass','models':[{'condition':c,'model':a,'best_epoch':2,'final_epoch':3,'cap_hit':False,'selected_validation_loss':.5} for c in CONDITIONS for a in ('A','N')]}));return [path,other]

class ReportFixture(unittest.TestCase):
 @unittest.skipUnless(shutil.which('pdflatex'), 'LaTeX unavailable')
 def test_synthetic_report_and_pdf(self):
  with tempfile.TemporaryDirectory(dir=fs.ROOT/'tmp',prefix='synthetic-report-') as name:
   root=Path(name);tables=root/'review/tables';tables.mkdir(parents=True)
   policies=[(c,a,s) for c in CONDITIONS for a in ARMS for s in SCREENS];seeds=(42,43,44)
   def row(c,a,s,seed):return {'condition':c,'arm':a,'screen':s,'seed':seed,'gross_return':.01,'sharpe':.2,'max_drawdown':.1,'turnover':20.}
   linked=[row(c,a,s,seed) for seed in seeds for c,a,s in policies]
   annual=[dict(row(c,a,s,seed),year=y) for y in (2023,2024,2025) for seed in seeds for c,a,s in policies]
   intervals=[{'screen':s,'contrast':name,'block_days':width,'estimate':.1,'lower':-.2,'upper':.3,'valid':5000,'undefined':0} for s in SCREENS for name in contrasts(s) for width in (7,3,14)]
   sens=[{'screen':s,'contrast':name,**{f'year_{y}':.1 for y in (2023,2024,2025)}} for s in SCREENS for name in contrasts(s)]
   for name,data in [('annual.json',annual),('linked.json',linked),('intervals.json',intervals),('sensitivity.json',sens),('slice_2024_2025.json',linked)]: (tables/name).write_text(json.dumps(data))
   (root/'DESIGN_FROZEN.json').write_text(json.dumps({'feature_dictionary':'synthetic fixture','primary':{},'contrasts':{},'execution':{},'optimisation':{},'versions':{},'expected':{}}));design_hash=fs.sha(root/'DESIGN_FROZEN.json')
   ev={'status':'pass_intermediate','design_sha256':design_hash,'annual_canonical':198,'linked_canonical':66,'daily_canonical':72336,'contrasts':44,'intervals':132,'tables':{p.name:fs.sha(p) for p in tables.iterdir()}}
   (root/'evaluation_intermediate.json').write_text(json.dumps(ev));postfiles=extra_fixture(root);cellrefs={}
   for fold in (1,2,3):
    for seed in seeds:
     cell=root/f'cells/fold{fold}_seed{seed}/COMMIT.json';cell.parent.mkdir(parents=True);cell.write_text('{}');cellrefs[str(cell.relative_to(root))]=fs.sha(cell)
     forecast=root/f'forecasts/fold{fold}_seed{seed}/COMMIT.json';forecast.parent.mkdir(parents=True);forecast.write_text('{}')
     diag=root/f'review/diagnostics/fold{fold}_seed{seed}.json';diag.write_text(json.dumps(diagnostics_fixture(fold,seed)))
     (diag.parent/f'fold{fold}_seed{seed}_COMMIT.json').write_text(json.dumps({'status':'pass_intermediate','sha256':fs.sha(diag),'cell_commit_sha256':fs.sha(cell),'forecast_commit_sha256':fs.sha(forecast)}))
   (root/'review/diagnostics/postdiagnostics_COMMIT.json').write_text(json.dumps({'status':'pass_intermediate','design_sha256':design_hash,'files':{str(p.relative_to(root)):fs.sha(p) for p in postfiles},'cells':cellrefs}))
   daily=np.random.default_rng(42).normal(0,.001,size=(1096,3,22))
   with patch.object(report,'ROOT',root),patch.object(report,'_daily',return_value=daily),patch.object(fs,'ROOT',root),patch.dict(os.environ,{'PHASE4A_GUARD_PID':'synthetic'}):out=report.run()
   self.assertEqual(out['status'],'pass_intermediate');self.assertTrue((root/'review/standalone.pdf').is_file());self.assertEqual(len(list((root/'review/figures').glob('*.pdf'))),15);self.assertFalse((root/'SCIENCE_COMPLETE.json').exists())
