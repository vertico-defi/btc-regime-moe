"""Combine actual bounded reference and 6A checks without approving enrollment."""
import hashlib,json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));from reference_roster import REFERENCE_SOURCE

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def receipt(name,status,adapter=None):
 path=ROOT/'receipts'/name;v=json.loads(path.read_text())
 if v.get('status')!=status or (adapter is not None and v.get('adapter_sha256')!=sha(HERE/adapter)):raise ValueError('incompatible evidence '+name)
 return v
def main():
 references=receipt('PARTIAL_REFERENCE_PARITY.json','pass_six_bounded_reference_checks');features=receipt('PARTIAL_FEATURE_PARITY_V2.json','pass_bounded_historical_feature_samples','features.py');hmm=receipt('PARTIAL_6A_HMM_PARITY.json','pass_bounded_fold3_causal_hmm_parity','regime.py');directions=receipt('PARTIAL_6A_DIRECTIONAL_PARITY.json','pass_partial_6a_directional_parity','regime.py');target=receipt('PARTIAL_INTEGRATED6A_TARGET_PARITY.json','pass_sampled_connected_6a_target_parity','thin_path.py');calls=receipt('PARTIAL_6A_CALLS.json','pass_6a_archived_scheduled_calls');segments=receipt('PARTIAL_6A_SEGMENTS.json','pass_6a_historical_account_segments');ref_segments=receipt('PARTIAL_REFERENCE_SEGMENTS.json','pass_reference_historical_account_segments')
 for name in ('account','experts','frozen'):
  if references['candidate_source_sha256'].get(name)!=sha(HERE/(name+'.py')):raise ValueError('reference source changed '+name)
 expected_ref={(phase,seed) for phase in ('gate_hierarchical_moe_phase3a_20261221T222741Z','gate_hierarchical_moe_phase3b_20261222T220651Z') for seed in (42,43,44)}
 if {(x['run'],x['seed']) for x in references['checks']}!=expected_ref or any(x['rows']<96 or x['max_abs_p']>1e-12 or x['max_abs_b']>1e-6 for x in references['checks']):raise ValueError('reference prediction coverage')
 if features['origins']<96 or max(features['max_abs'].values())>1e-10 or hmm['rows']<2000000 or hmm['max_abs_error']>1e-10 or directions['rows']<96 or directions['max_absolute_probability_error']>1e-12 or directions['max_absolute_head_error']>1e-12 or directions['decision_mismatches'] or target['origins']<96 or target['call_mismatches'] or target['max_abs']['6A']>1e-12 or target['max_abs']['state']>1e-10 or target['max_abs']['reference_breakout']>1e-6:raise ValueError('feature, HMM or 6A direction evidence')
 expected6={(seed,policy) for seed in (42,43,44) for policy in ('G','GC','H','S','P')}
 if {(x['seed'],x['policy']) for x in calls['cells']}!=expected6 or any(x['rows']!=522725 or x['call_mismatches'] for x in calls['cells']):raise ValueError('6A full-clock calls')
 if {(x['seed'],x['policy']) for x in segments['cells']}!=expected6 or any(x['duration_ms']!=7200000 or x['max_abs_equity']>2e-10 or x['order_mismatches'] or x['position_mismatches'] for x in segments['cells']):raise ValueError('6A stateful segments')
 expected_refseg={(seed,arm) for seed in (42,43,44) for arm in ('F','A','N','S','Aj','Nj')}
 if {(x['seed'],x['arm']) for x in ref_segments['cells']}!=expected_refseg or any(x['duration_ms']!=7200000 or x['max_abs_equity']>2e-10 or x['order_mismatches'] or x['position_mismatches'] for x in ref_segments['cells']):raise ValueError('reference stateful segments')
 tasks={'parity_reference','parity_features_v2','parity_hmm','parity6a','parity_integrated6a_target','parity_6a_calls','segment_6a','segment_reference'};health=ROOT/'logs/health.jsonl';exits={x.get('task') for x in (json.loads(line) for line in health.read_text().splitlines()) if x.get('state')=='exited' and x.get('returncode')==0}
 if not tasks<=exits:raise ValueError('missing guarded verification exit evidence')
 source_keys={x['key'] for x in json.loads((ROOT/'MODEL_INVENTORY.json').read_text())['labels']};six=[f'6A.{policy}.p20.e{seed}' for seed in (42,43,44) for policy in ('G','GC','H','S','P')];roster=list(REFERENCE_SOURCE)+six
 if len(roster)!=33 or len(set(roster))!=33 or not set(six)<=source_keys or not set(REFERENCE_SOURCE.values())<=source_keys:raise ValueError('subset roster mismatch')
 names=('PARTIAL_REFERENCE_PARITY.json','PARTIAL_FEATURE_PARITY_V2.json','PARTIAL_6A_HMM_PARITY.json','PARTIAL_6A_DIRECTIONAL_PARITY.json','PARTIAL_INTEGRATED6A_TARGET_PARITY.json','PARTIAL_6A_CALLS.json','PARTIAL_6A_SEGMENTS.json','PARTIAL_REFERENCE_SEGMENTS.json');result={'status':'pass_bounded_historical_subset_evidence_only','roster':roster,'reference_accounts':18,'phase6a_policies':15,'receipt_sha256':{n:sha(ROOT/'receipts'/n) for n in names},'code_sha256':sha(HERE/'historical_subset_evidence.py'),'limitations':['Historical evidence only: this is not pilot approval, production enrollment, alias proof, full inventory coverage or live-service acceptance.','Evidence includes sampled adapter inputs and bounded historical account segments; not every historical account state was re-executed.']};out=ROOT/'receipts/HISTORICAL_33_EVIDENCE.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':result['status'],'references':18,'phase6a':15}),flush=True)
if __name__=='__main__':main()
