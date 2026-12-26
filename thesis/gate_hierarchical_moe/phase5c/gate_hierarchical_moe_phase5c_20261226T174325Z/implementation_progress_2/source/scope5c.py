"""Strictly separate isolated synthetic fixtures from the real experiment."""
import os,re
from pathlib import Path
import parent_audit5c as auth
def fixture(root):
 root=Path(root).absolute()
 base=auth.ROOT/'tmp/rehearsal'
 if root==auth.ROOT:return False
 if root.is_symlink() or root.resolve()!=root or root.parent!=base or not re.fullmatch(r'fixture_[0-9a-f]{16}',root.name):raise ValueError('unsafe synthetic workspace')
 marker=root/'SYNTHETIC_ONLY'
 if marker.is_symlink() or not marker.is_file() or marker.read_text()!='phase5c-synthetic-only-v1\n':raise ValueError('missing synthetic-only marker')
 return True
def parent(root):return Path(root)/'synthetic_parent' if fixture(root) else auth.PARENT
def from_environment():
 value=os.environ.get('PHASE5C_FIXTURE_ROOT')
 if value is None:return auth.ROOT
 root=Path(value).absolute()
 if not fixture(root):raise ValueError('production root is not a fixture')
 return root
