"""Freeze production configuration only after the actual pilot and recovery."""
import json
from pathlib import Path
import freeze5c,numerics5c,parent_audit5c as auth,store5c
def run(root,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 design=freeze5c.verify(root);pilot=root/'pilot/INTEGRATED_VERIFIED.json';recovery=root/'pilot/RECOVERY_VERIFIED.json';budget=root/'pilot/STORAGE_BUDGET.json';p=json.loads(pilot.read_text());r=json.loads(recovery.read_text());b=json.loads(budget.read_text())
 if p.get('status')!='pass_integrated_real_pilot' or p.get('design_sha256')!=design or set(p.get('accounts',{}))!=set(numerics5c.POLICIES) or r.get('status')!='pass_real_pilot_recovery' or r.get('design_sha256')!=design or r.get('pilot_sha256')!=auth.sha(pilot) or r.get('recovered_matches_pilot') is not True or r.get('corrupted_commit_rejected') is not True or r.get('second_resume_new_replays')!=0 or b.get('status')!='pass_pilot_measured_storage_budget' or b.get('pilot_sha256')!=auth.sha(pilot) or b.get('shortfall_bytes')!=0:raise ValueError('pilot, recovery or storage prerequisite incomplete')
 config={'status':'frozen_complete','design_sha256':design,'pilot_sha256':auth.sha(pilot),'recovery_sha256':auth.sha(recovery),'storage_budget_sha256':auth.sha(budget),'inventory':{'new_accounts':3,'inherited_accounts':18,'aliases':6,'linked_paths':9,'intervals':36},'screen':'p20','costs':0,'reserved_start_ms':numerics5c.STOP,'policy_order':list(numerics5c.POLICIES)};store5c.put_once(root/'CONFIG_FROZEN.json',store5c.encode(config));return config
