"""Synthetic end-to-end report/archive/local Git path, never contacts GitHub."""
import hashlib,json,os,shutil,tempfile,unittest
from pathlib import Path
import numpy as np
import cross_keys,linked4b,review4b,archive4b,publish4b,fixture_publication4b,fixture_guard4b
PROD=Path(__file__).resolve().parents[2]
def sh(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Context:
 def guard(self):return fixture_guard4b.valid()
class Core:
 def __init__(self,root):self.root=root
 def design(self):return sh(self.root/'DESIGN_FROZEN.json')
class FixturePublicationFocus(unittest.TestCase):
 def test_report_archive_and_network_isolated_local_git(self):
  # This is an isolated publication-component test, not the full scheduler rehearsal.
  with tempfile.TemporaryDirectory(prefix='publish-focus-',dir=PROD/'tmp') as td:
   root=Path(td).resolve();(root/'SYNTHETIC_ONLY').write_text('phase4b-synthetic-fixture-v1\n');(root/'tmp').mkdir()
   shutil.copyfile(PROD/'PROTOCOL.md',root/'PROTOCOL.md');src=root/'phase4b_runner/src';src.mkdir(parents=True)
   names=('fixture_git4b.py','publish4b.py','public_aggregate4b.py','public_figures4b.py','offline_verify4b.py','pdf_layout4b.py')
   for name in names:shutil.copyfile(PROD/'phase4b_runner/src'/name,src/name)
   launch=root/'phase4b_runner/launch.sh';launch.write_text('#!/bin/sh\nexit 0\n');inventory={'src/'+n:sh(src/n) for n in names}|{'launch.sh':sh(launch)}
   (root/'CODE_MANIFEST.json').write_text(json.dumps(inventory));design=root/'DESIGN_FROZEN.json';design.write_text(json.dumps({'status':'frozen_complete','pipeline_integrated':True,'scope':'synthetic-only'}))
   (root/'CONFIG_FROZEN.json').write_text('{}\n');pilot=root/'pilot';pilot.mkdir();(pilot/'INTEGRATED_VERIFIED.json').write_text(json.dumps({'status':'pass','design_sha256':sh(design),'canonical_accounts':8,'recovery':{'fixture':{'status':'pass'}}}))
   rng=np.random.default_rng(2026);records=[]
   for k in cross_keys.KEYS:
    dates=linked4b.DATES[linked4b.PARTS[k.fold-1]];daily=rng.normal(.0001,.001,size=len(dates)).astype('float64');w=np.r_[1.,np.cumprod(1+daily)];ext=np.array([w.min(),w.max(),w[-1],np.max(1-w/np.maximum.accumulate(w)),2.],dtype='float64')
    records.append(linked4b.Annual(k,dates,daily,ext,'4a' if k.inherited else '4b'))
   meta={'fold':1,'e':42,'g':42,'condition':'X1','arm':'A'}
   gate={**meta,'screen':'all','rows':2,'mean_max_weight':.6,'mean_entropy':.7,'mean_effective_experts':2.,'best_epoch':4};rel={**meta,'screen':'all','version':'raw','bin':4,'count':2,'mean_probability':.45,'observed_rate':.5}
   trade={**meta,'fills':3,'submitted':4,'cancelled':1,'exit_counts':{'hit':1,'timeout':1,'gap':1},'exit_log_wealth':{'hit':.1,'timeout':-.01,'gap':0.}}
   match={'fold':1,'e':42,'g':42,'left':'X1|A','right':'X2|A','left_entries':3,'right_entries':4,'common_same':1,'opposite':1,'left_only':1,'right_only':2};div={**meta,'expert_i':1,'expert_j':2,'hits':2,'forecast_correlation':.5,'residual_correlation':.2,'direction_disagreement':.1}
   score={**meta,'screen':'all','version':'raw','hits':2,'observed':2,'tp':1,'fp':0,'fn':1,'tn':0,'direction_log_loss':.5,'direction_brier':.2,'joint_log_loss':.8,'joint_brier':.3,'breakout_log_loss':.6,'breakout_brier':.1}
   diag={'matching_totals':[match],'gate_stability':[gate],'reliability':[rel],'trade_summary':[trade],'expert_diversity':[div],'prediction_summary':[score],'expert_prediction':[{**score,'expert':1}],'fit_diagnostics':[{'best_epoch':4}],'feature_support':[{'fixture':True}],'fixed_benchmark':[{'upstream_seed':42,'gross_return':.1,'sharpe':.2,'max_drawdown':.3,'turnover':5.}],'breakout_masks':[{**meta,'fold':f,'pass_counts':{'42':2,'43':2,'44':2},'common_pass_count':2,'disagreement':{'42_43':0,'42_44':0,'43_44':0}} for f in (1,2,3)]}
   diagdir=root/'review/diagnostics';diagdir.mkdir(parents=True);(diagdir/'AGGREGATE.json').write_text(json.dumps(diag))
   ctx=Context();review4b.report(root,records,diag,guard_check=ctx.guard,synthetic_only=True)
   (root/'SCIENCE_COMPLETE.json').write_text(json.dumps({'status':'pass','scope':'synthetic-only','counts':{'annual':108,'daily':39456}}));archive4b.run(root,guard_check=ctx.guard)
   h=fixture_publication4b.FixturePublication(root,ctx,Core(root))
   for stage in publish4b.STAGES:publish4b.prepare(root,stage,synthetic_only=True)
   summary=json.loads((root/'publication/snapshots/final_results/verification/final_summary.json').read_text());self.assertEqual(summary['counts']['daily_return_observations'],39456);self.assertNotIn('daily',summary['counts'])
   result=h._run_local_git();self.assertEqual(result['scope'],'synthetic-only');self.assertTrue(result['network_isolated']);self.assertEqual(set(result['milestones']),set(publish4b.STAGES))
   try:h._publication_check(None,None,root)
   finally:
    scratch=Path(result['local_git_path']);self.assertEqual(scratch.parent,Path('/tmp').resolve());self.assertNotIn(PROD,scratch.parents);shutil.rmtree(scratch)
if __name__=='__main__':unittest.main()
