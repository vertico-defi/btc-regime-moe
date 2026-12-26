"""Fail-closed scientific design and dependency verification."""
import json
from pathlib import Path
import parent_audit5c as auth
def verify(root):
 root=Path(root).resolve(strict=True);path=root/'DESIGN_FROZEN.json'
 if path.is_symlink() or not path.is_file():raise ValueError('Phase 5C scientific design has not been frozen')
 d=json.loads(path.read_text())
 if d.get('status')!='frozen_complete' or d.get('protocol_sha256')!=auth.sha(root/'PROTOCOL.md') or d.get('inventory')!={'new_accounts':3,'inherited_accounts':18,'aliases':6,'linked_paths':9,'intervals':36}:raise ValueError('invalid scientific design')
 for name,digest in d['source_sha256'].items():
  p=root/name
  if p.is_symlink() or not p.is_file() or auth.sha(p)!=digest:raise ValueError('frozen implementation changed: '+name)
 for name,digest in d['verification_sha256'].items():
  p=root/name
  if p.is_symlink() or not p.is_file() or auth.sha(p)!=digest:raise ValueError('frozen verification evidence changed: '+name)
 required={'receipts/PARENT_METADATA.json','receipts/PARENT_ACCOUNTS.json','receipts/PARENT_GRID_F1.json','receipts/PARENT_GRID_F2.json','receipts/PARENT_GRID_F3.json','receipts/INSPECTION_PRE_FREEZE.json','receipts/INSPECTION_PRE_FREEZE_INDEPENDENT.json','receipts/SYNTHETIC_REHEARSAL.json'}
 if not required.issubset(d['verification_sha256']):raise ValueError('incomplete pre-freeze evidence')
 return auth.sha(path)
