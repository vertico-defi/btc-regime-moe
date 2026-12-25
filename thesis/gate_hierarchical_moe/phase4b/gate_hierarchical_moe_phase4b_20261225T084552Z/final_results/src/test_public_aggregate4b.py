"""Synthetic privacy and count-conservation checks for public summaries."""
import unittest
import public_aggregate4b
class PublicAggregate(unittest.TestCase):
 def test_no_account_or_seed_keys_and_conservation(self):
  meta={'fold':1,'e':42,'g':43,'condition':'X1','arm':'A'}
  gate={**meta,'screen':'all','rows':2,'mean_max_weight':.6,'mean_entropy':.7,'mean_effective_experts':2.,'best_epoch':4}
  rel={**meta,'screen':'all','version':'raw','bin':4,'count':2,'mean_probability':.45,'observed_rate':.5}
  trade={**meta,'fills':3,'submitted':4,'cancelled':1,'exit_counts':{'hit':1,'timeout':1,'gap':1},'exit_log_wealth':{'hit':.1,'timeout':-.01,'gap':0.}}
  match={'fold':1,'e':42,'g':43,'left':'X1|A','right':'X2|A','left_entries':3,'right_entries':4,'common_same':1,'opposite':1,'left_only':1,'right_only':2}
  div={**meta,'expert_i':1,'expert_j':2,'hits':2,'forecast_correlation':.5,'residual_correlation':.2,'direction_disagreement':.1}
  score={**meta,'screen':'all','version':'raw','hits':2,'observed':2,'tp':1,'fp':0,'fn':1,'tn':0,'direction_log_loss':.5,'direction_brier':.2,'joint_log_loss':.8,'joint_brier':.3,'breakout_log_loss':.6,'breakout_brier':.1}
  expert={**score,'expert':1};bench={'upstream_seed':42,'gross_return':.1,'sharpe':.2,'max_drawdown':.3,'turnover':5.}
  d={'gate_stability':[gate],'reliability':[rel],'trade_summary':[trade],'matching_totals':[match],'expert_diversity':[div],'prediction_summary':[score],'expert_prediction':[expert],'fixed_benchmark':[bench]}
  out=public_aggregate4b.aggregate(d)
  for rows in out.values():
   for row in rows:self.assertTrue({'fold','e','g','upstream_seed','gate_seed','account_id'}.isdisjoint(row))
  q=out['matching_aggregate.json'][0];self.assertEqual((q['left_entries'],q['right_entries']),(q['common_same']+q['opposite']+q['left_only'],q['common_same']+q['opposite']+q['right_only']))
  d['matching_totals'][0]['left_entries']=99
  with self.assertRaisesRegex(ValueError,'conservation'):public_aggregate4b.aggregate(d)
if __name__=='__main__':unittest.main()
