"""Fail-closed inspection acceptance check for the additive amendment."""
import hashlib,json
from pathlib import Path

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def check_inspector(inventory, inspector, approval, evidence):
    inventory=Path(inventory);inspector=Path(inspector);approval=Path(approval);evidence=Path(evidence)
    if not inspector.is_file() or inspector.is_symlink():raise ValueError('authenticated inspector module missing')
    manifest=json.loads(inventory.read_text())
    if manifest.get('src/inspect5b.py')!=sha(inspector):raise ValueError('authenticated inspector module changed')
    if not approval.is_file() or approval.is_symlink():raise ValueError('operational inspection deviation has not been accepted')
    a=json.loads(approval.read_text())
    if a.get('status')!='accepted_operational_deviation' or a.get('evidence_sha256')!=sha(evidence):raise ValueError('operational amendment or evidence is invalid')
    return True
