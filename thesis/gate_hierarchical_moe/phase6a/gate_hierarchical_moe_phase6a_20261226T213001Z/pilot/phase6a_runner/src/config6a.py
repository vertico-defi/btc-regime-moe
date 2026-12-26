"""Seal production configuration only after the actual pilot and recovery pass."""
import hashlib,json
from pathlib import Path
import scope6a
import design6a,store6a
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design=design6a.verify(ROOT);requirements={'pilot/INTEGRATED_VERIFIED.json':scope6a.status('pass_real_pilot_all_five_policies'),'pilot/RECOVERY_VERIFIED.json':scope6a.status('pass_real_fit_forecast_replay_recovery'),'pilot/STORAGE_BUDGET.json':scope6a.status('pass_measured_storage_budget')};hashes={}
 for name,status in requirements.items():
  p=ROOT/name;v=json.loads(p.read_text())
  if v.get('status')!=status or v.get('design_sha256')!=design:raise ValueError('pilot prerequisite '+name)
  hashes[name]=sha(p)
 out={'status':'frozen_complete','design_sha256':design,'prerequisite_sha256':hashes,'accounts':45,'policy_order':['G','GC','H','S','P'],'seeds':[42,43,44],'reserved_start_ms':1767225600000,'execution':'p20 gross midpoint, zero costs','fit_inheritance':'fold1 pilot artifacts adopted only after exact binding verification'};store6a.put_once(ROOT/'CONFIG_FROZEN.json',store6a.encode(out));return out
