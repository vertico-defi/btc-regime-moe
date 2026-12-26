"""Strictly separate synthetic and disposable-recovery workspaces."""
import re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def fixture(root=ROOT):
 root=Path(root).resolve(strict=True)
 if root.parent.name!='rehearsal' or root.parent.parent.name!='tmp' or not re.fullmatch(r'fixture_[0-9a-f]{16}',root.name):return False
 production=root.parent.parent.parent
 if production.parent!=Path.home()/'TradingUni/experiments' or not re.fullmatch(r'gate_hierarchical_moe_phase6a_[0-9]{8}T[0-9]{6}Z',production.name):return False
 marker=root/'SYNTHETIC_ONLY'
 if root.is_symlink() or marker.is_symlink() or not marker.is_file() or marker.read_text()!='phase6a-synthetic-only-v1\n':raise ValueError('invalid synthetic fixture marker')
 return True
def production_root(root=ROOT):
 root=Path(root).resolve(strict=True)
 return root.parent.parent.parent if fixture(root) else root
def parent5b(root=ROOT):
 root=Path(root).resolve(strict=True)
 return root/'synthetic_parent5b' if fixture(root) else root.parent/'gate_hierarchical_moe_phase5b_20261226T110718Z'
def parent5a(root=ROOT):
 root=Path(root).resolve(strict=True)
 return root/'synthetic_parent5a' if fixture(root) else root.parent/'gate_hierarchical_moe_phase5a_20261225T152253Z'
def recovery(path):
 p=Path(path).resolve(strict=True);base=(ROOT/'tmp/recovery').resolve()
 if base not in p.parents:return False
 rel=p.relative_to(base)
 if not rel.parts or not rel.parts[0].startswith('recovery_'):return False
 top=base/rel.parts[0];marker=top/'RECOVERY_ONLY'
 if top.is_symlink() or marker.is_symlink() or not marker.is_file() or marker.read_text()!='phase6a-disposable-recovery-v1\n':raise ValueError('invalid recovery marker')
 return True

def status(name):
 return 'synthetic_only:'+name if fixture(ROOT) else name
