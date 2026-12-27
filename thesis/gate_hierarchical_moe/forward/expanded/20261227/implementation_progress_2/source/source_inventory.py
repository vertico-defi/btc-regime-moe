"""Capture immutable file-level predecessor evidence without reading market data."""
import hashlib,json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];EX=ROOT.parent
NAMES={'1B':'gate_hierarchical_moe_phase1b_20261219','1C':'gate_hierarchical_moe_phase1c_20261219T170338Z','1D':'gate_hierarchical_moe_phase1d_20261219T175034Z','1E':'gate_hierarchical_moe_phase1e_20261219T191902Z','1F':'gate_hierarchical_moe_phase1f_20261220T173246Z','2':'gate_hierarchical_moe_phase2_20261221T095433Z','3A':'gate_hierarchical_moe_phase3a_20261221T222741Z','3B':'gate_hierarchical_moe_phase3b_20261222T220651Z','3C':'gate_hierarchical_moe_phase3c_20261223T181655Z','3D':'gate_hierarchical_moe_phase3d_20261224T081945Z','4A':'gate_hierarchical_moe_phase4a_20261224T143203Z','4B':'gate_hierarchical_moe_phase4b_20261225T084552Z','5A':'gate_hierarchical_moe_phase5a_20261225T152253Z','5B':'gate_hierarchical_moe_phase5b_20261226T110718Z','5C':'gate_hierarchical_moe_phase5c_20261226T174325Z','6A':'gate_hierarchical_moe_phase6a_20261226T213001Z'}
FILES=('PROTOCOL.md','DESIGN_FROZEN.json','CODE_MANIFEST.json','SCIENCE_COMPLETE.json','PHASE3C_COMPLETE.json','PHASE3D_COMPLETE.json','PHASE4B_COMPLETE.json','PHASE5A_COMPLETE.json','correction_v1/AMENDED_ACCEPTANCE.json','PHASE5B_AMENDED_ACCEPTED.json','PHASE5C_COMPLETE.json','PHASE6A_COMPLETE.json')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 entries=[]
 for phase,name in NAMES.items():
  directory=EX/name;files={}
  if directory.is_dir() and not directory.is_symlink():
   for name2 in FILES:
    p=directory/name2
    if p.is_file() and not p.is_symlink():files[name2]={'bytes':p.stat().st_size,'sha256':sha(p)}
  entries.append({'phase':phase,'workspace':name,'directory_present':directory.is_dir(),'evidence_files':files,'deployment_eligibility':'pending independent full provenance, adapter and parity verification'})
 result={'schema':'expansion-predecessor-evidence-v1','protocol_sha256':sha(ROOT/'PROTOCOL.md'),'scope':'metadata and small receipts only; no market observations, models or live records','sources':entries,'phase1_and_other_completed_strategy_discovery':'pending','full_manifest_and_amendment_verification':'pending'};path=ROOT/'SOURCE_INVENTORY.json';fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':'source_evidence_recorded_not_yet_reconciled','sources':len(entries),'sha256':sha(path)}))
if __name__=='__main__':main()
