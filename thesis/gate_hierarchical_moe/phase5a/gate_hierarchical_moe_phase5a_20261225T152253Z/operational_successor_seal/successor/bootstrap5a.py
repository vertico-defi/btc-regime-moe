"""Fail-closed identity checks for the sealed operational successor."""
import hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lineage5a

ASSETS=('inspection/successor/bootstrap5a.py','inspection/successor/lineage5a.py',
'inspection/successor/verify_candidate5a.py','inspection/successor/publish_candidate5a.py','inspection/successor/verify_guard5a.py',
'inspection/successor/verify_worker5a.py','inspection/inspect.sh',
'inspection/inspect_guard5a.py','inspection/inspect_worker5a.py',
'inspection/successor/launcher_candidate.sh','inspection/successor/snapshot5a.py',
'inspection/successor/test_snapshot5a.py','inspection/successor/test_lineage5a.py',
'inspection/successor/test_bootstrap5a.py','inspection/successor/test_launcher5a.py',
'inspection/successor/test_diffs5a.py','inspection/successor/seal5a.py')
ORIGINAL_DESIGN='54c2b5da917c6bd0b1be1d1ae61b229ebadfe2c595d1b8b99248bf7ffc402cd9'

def sha(p):return lineage5a.digest(p)

def check(root):
 root=Path(root).absolute()
 if root.is_symlink() or root.resolve()!=root:raise ValueError('unsafe root')
 p=root/'inspection/successor/SUCCESSOR_FROZEN.json'
 if p.is_symlink() or not p.is_file():raise ValueError('successor seal missing')
 seal=json.loads(p.read_text())
 if set(seal)!={'schema','status','original_design_sha256','original_snapshot_receipt_sha256','launcher_sha256','assets','reason','scientific_design_changed'} or seal['schema']!='phase5a-operational-successor-v1' or seal['status']!='sealed' or seal['original_design_sha256']!=ORIGINAL_DESIGN or seal['scientific_design_changed'] is not False:raise ValueError('invalid successor seal')
 if set(seal['assets'])!=set(ASSETS):raise ValueError('successor asset inventory')
 for name,want in seal['assets'].items():
  if sha(root/name)!=want:raise ValueError('successor asset changed '+name)
 snapshot=root/'inspection/successor/original_generation'
 if sha(snapshot/'SNAPSHOT.json')!=seal['original_snapshot_receipt_sha256']:raise ValueError('original snapshot receipt changed')
 result=lineage5a.validate(root,snapshot,seal['launcher_sha256'])
 if result['original_design_sha256']!=ORIGINAL_DESIGN:raise ValueError('wrong original generation')
 return result
if __name__=='__main__':
 if len(sys.argv)!=2:raise ValueError('root required')
 check(sys.argv[1])
