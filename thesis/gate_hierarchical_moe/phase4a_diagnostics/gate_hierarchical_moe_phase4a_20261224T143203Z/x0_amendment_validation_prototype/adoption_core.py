"""Staged immutable model-adoption checks; does not alter frozen artifacts.

This module is not integrated into a production runner and issues no receipts.
Callers must authenticate the audit and both design files separately.
"""
import hashlib,json
from pathlib import Path

METADATA=frozenset({'code_sha256','launcher_sha256','evidence_sha256','amendment_sha256','versions','status','pipeline_integrated','predecessor_design_sha256'})
UNCHANGED_FIT_SOURCES=('fit_core4a.py','mixture4a.py','mixture3a_reference.py','model_inputs4a.py','support4a.py','training_labels4a.py')

def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
 return h.hexdigest()

def scientific_core(design):
 if design.get('status')!='frozen_complete' or design.get('pipeline_integrated') is not True:raise ValueError('incomplete design')
 return {key:value for key,value in design.items() if key not in METADATA}

def verify_design_pair(original,amended):
 if scientific_core(original)!=scientific_core(amended):raise ValueError('scientific design changed')
 if original.get('versions')!=amended.get('versions'):raise ValueError('runtime versions changed; independent revalidation required')
 for name in UNCHANGED_FIT_SOURCES:
  if original['code_sha256'].get(name)!=amended['code_sha256'].get(name) or not original['code_sha256'].get(name):raise ValueError('fit dependency changed '+name)
 return True

def verify_candidate(original_design_path,target_design_path,audit_path,entry,source_dir,current_training_hash,current_validation_hash):
 original_path=Path(original_design_path);target=Path(target_design_path);audit_file=Path(audit_path)
 for path in (original_path,target,audit_file):
  if path.is_symlink() or not path.is_file():raise ValueError('unsafe provenance input')
 original_design=json.loads(original_path.read_text());amended_design=json.loads(target.read_text());audit=json.loads(audit_file.read_text())
 verify_design_pair(original_design,amended_design)
 target_design_sha=sha(target)
 source_design_sha=audit.get('design_sha256')
 if audit.get('status')!='pass_audit_only' or source_design_sha!=sha(original_path) or amended_design.get('predecessor_design_sha256')!=source_design_sha:raise ValueError('source audit identity')
 if amended_design.get('evidence_sha256',{}).get('x0_fit_adoption_audit.json')!=sha(audit_file):raise ValueError('adoption audit not bound to target design')
 if entry not in audit.get('entries',[]):raise ValueError('entry is not in source audit')
 if not entry.get('substantively_eligible_for_adoption') or (entry.get('condition')=='X0' and entry.get('model') in ('A','N')):raise ValueError('changed X0 gates may not be adopted')
 if (current_training_hash,current_validation_hash)!=(entry['training_sha256'],entry['validation_sha256']):raise ValueError('training inputs changed')
 source=Path(source_dir);marker=source/'COMMIT.json';selected=source/'selected.npz';head=source/'checkpoints/HEAD.json'
 for p in (marker,selected,head):
  if p.is_symlink() or not p.is_file():raise ValueError('unsafe source artifact')
 if sha(marker)!=entry['commit_sha256'] or sha(selected)!=entry['selected_sha256']:raise ValueError('source artifact changed')
 m=json.loads(marker.read_text());pointer=json.loads(head.read_text());filename=Path(pointer['file'])
 if filename.name!=str(filename) or filename.is_absolute():raise ValueError('unsafe checkpoint pointer')
 checkpoint=head.parent/filename
 if checkpoint.is_symlink() or sha(checkpoint)!=pointer['sha256'] or sha(checkpoint)!=entry['checkpoint_sha256']:raise ValueError('source checkpoint changed')
 if (m['ident']['training_sha256'],m['ident']['validation_sha256'])!=(current_training_hash,current_validation_hash) or m['selected_sha256']!=entry['selected_sha256']:raise ValueError('commit input binding')
 return {'status':'verified_adoption','source_design_sha256':source_design_sha,'target_design_sha256':target_design_sha,'source_commit_sha256':sha(marker),'source_selected_sha256':sha(selected),'source_checkpoint_sha256':sha(checkpoint),'training_sha256':current_training_hash,'validation_sha256':current_validation_hash,'condition':entry['condition'],'model':entry['model'],'note':'Original receipt and fingerprint remain unchanged.'}
