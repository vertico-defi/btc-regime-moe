"""Staged checks for a two-part, hash-linked Phase 4A amendment chain.

This module does not freeze a design or mutate research artifacts.
"""
import json,re
from pathlib import Path
from adoption_core import sha,verify_design_pair
HEX=re.compile(r'^[0-9a-f]{64}$')

def _safe(root,relative):
 p=Path(relative)
 if p.is_absolute() or '..' in p.parts or not p.parts:raise ValueError('unsafe amendment path')
 root=Path(root).resolve();result=root/p
 if result.is_symlink() or not result.is_file() or not result.resolve().is_relative_to(root):raise ValueError('missing or unsafe amendment input')
 return result

def verify_legacy(root,design):
 result={}
 for name,want in design.get('amendment_sha256',{}).items():
  path=_safe(root,name)
  if sha(path)!=want:raise ValueError('legacy amendment hash mismatch')
  item=json.loads(path.read_text());folder=path.parent
  if item.get('scientific_definition_changed') is not False:raise ValueError('legacy scientific change')
  if sha(_safe(folder,'DESIGN_FROZEN.json'))!=item.get('prior_design_sha256') or sha(_safe(folder,'CODE_MANIFEST.json'))!=item.get('prior_code_manifest_sha256'):raise ValueError('legacy prior design evidence')
  if item.get('new_test_sha256')!=design['code_sha256'].get('test_freeze4a.py'):raise ValueError('legacy repair code mismatch')
  result[name]=want
 return result

def verify_proposal(root,original_path,proposed_design_path,proposal_path):
 old_path=Path(original_path);new_path=Path(proposed_design_path);plan_path=Path(proposal_path)
 for p in (old_path,new_path,plan_path):
  if p.is_symlink() or not p.is_file():raise ValueError('unsafe design input')
 old=json.loads(old_path.read_text());new=json.loads(new_path.read_text());plan=json.loads(plan_path.read_text());verify_design_pair(old,new);legacy=verify_legacy(root,old)
 if plan.get('schema')!='phase4a-implementation-amendment-v1' or plan.get('scientific_definition_changed') is not False:raise ValueError('invalid amendment schema')
 oldsha=sha(old_path)
 if plan.get('original_design_sha256')!=oldsha or new.get('predecessor_design_sha256')!=oldsha:raise ValueError('predecessor mismatch')
 if new.get('amendment_sha256',{}).get('x0_amendment_proposal.json')!=sha(plan_path):raise ValueError('proposal is not bound to amended design')
 if new.get('amendment_sha256',{}).get('legacy')!=legacy:raise ValueError('legacy amendment chain missing')
 changes={key:{'old_sha256':old['code_sha256'].get(key),'new_sha256':new['code_sha256'].get(key)} for key in set(old['code_sha256'])|set(new['code_sha256']) if old['code_sha256'].get(key)!=new['code_sha256'].get(key)}
 if plan.get('code_changes')!=changes or not changes:raise ValueError('incomplete code change inventory')
 for name,want in plan.get('evidence_sha256',{}).items():
  if not HEX.fullmatch(want) or sha(_safe(root,name))!=want:raise ValueError('diagnostic evidence mismatch')
 for key in ('reason','affected_dependencies','retained_artifacts','eligible_reuse','regenerate'):
  if not plan.get(key):raise ValueError('missing amendment field '+key)
 return {'status':'proposal_verified_only','predecessor_design_sha256':oldsha,'proposed_design_sha256':sha(new_path),'proposal_sha256':sha(plan_path),'legacy_amendments':len(legacy),'changed_code_files':len(changes)}

def verify_seal(proposal_result,receipt_path):
 receipt=json.loads(Path(receipt_path).read_text())
 for key in ('predecessor_design_sha256','proposal_sha256'):
  if receipt.get(key)!=proposal_result[key]:raise ValueError('seal evidence mismatch')
 if receipt.get('amended_design_sha256')!=proposal_result['proposed_design_sha256'] or receipt.get('status')!='sealed':raise ValueError('amended design not sealed')
 return True
