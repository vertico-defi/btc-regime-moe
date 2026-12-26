"""Create a private source-identical synthetic rehearsal namespace."""
import json,secrets,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));import design6a,guard_identity6a,scope6a,store6a
if not guard_identity6a.guarded() or scope6a.fixture(ROOT):raise RuntimeError('real guarded worker required')
base=ROOT/'tmp/rehearsal';base.mkdir(mode=0o700,parents=True,exist_ok=True);fixture=base/('fixture_'+secrets.token_hex(8));fixture.mkdir(mode=0o700);(fixture/'SYNTHETIC_ONLY').write_text('phase6a-synthetic-only-v1\n');scope6a.fixture(fixture)
shutil.copyfile(ROOT/'PROTOCOL.md',fixture/'PROTOCOL.md');shutil.copyfile(ROOT/'space_budget.json',fixture/'space_budget.json');shutil.copytree(ROOT/'phase6a_runner',fixture/'phase6a_runner',ignore=shutil.ignore_patterns('__pycache__','*.pyc'));shutil.copytree(ROOT/'tests',fixture/'tests',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
for name in ('receipts','logs','tmp'):(fixture/name).mkdir(mode=0o700,exist_ok=True)
if design6a.sources(ROOT)!=design6a.sources(fixture):raise ValueError('fixture source copy mismatch')
value={'status':'synthetic_fixture_prepared','fixture_root':str(fixture),'source_sha256':design6a.sources(ROOT),'scope':'synthetic_only'};store6a.put_once(ROOT/'receipts/fixtures'/(fixture.name+'.json'),store6a.encode(value));print(json.dumps(value),flush=True)
