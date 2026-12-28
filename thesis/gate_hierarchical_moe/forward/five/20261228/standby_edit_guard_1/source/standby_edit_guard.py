"""Read-only edit-scope check for a running data-only standby.

This is a precaution, not permission to edit unlisted files or a complete
proof of all transitive dependencies. It never signals or changes a service.
"""
import argparse,ast,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];SRC=ROOT/'src';EX=ROOT.parent
sys.path.insert(0,str(SRC))
import service_identity

def literal(path,name):
 tree=ast.parse(path.read_bytes(),filename=str(path))
 for node in tree.body:
  if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in node.targets):return ast.literal_eval(node.value)
 raise ValueError('missing source binding declaration '+name)

def bindings(root=ROOT):
 root=Path(root).absolute();src=root/'src';ex=root.parent;protected={}
 def add(path,reason):protected.setdefault(Path(path).absolute().resolve(),set()).add(reason)
 for name in literal(src/'standby_entry.py','SOURCES'):add(src/name,'sealed standby source')
 for symbol in ('REQUIRED_SOURCE','REQUIRED_TESTS'):
  for name in literal(src/'standby_readiness.py',symbol):add(src/name,'source-bound candidate readiness')
 for filename in ('source_tests_v2_receipt.json','pilot_entry_tests_v9_receipt.json'):
  path=root/filename;data=json.loads(path.read_bytes());add(path,'standby preflight evidence')
  for key in data.get('source_sha256',{}):
   if filename.startswith('source_tests'):
    group,sep,name=key.partition('/')
    if sep!='/' or group not in ('local','inherited') or Path(name).name!=name:raise ValueError('unexpected source binding')
    add((src if group=='local' else ex/'gate_moe_forward_expanded/src')/name,'source-bound pilot preflight')
   else:
    if Path(key).name!=key:raise ValueError('unexpected entry binding')
    add(src/key,'source-bound pilot entry')
 for path in root.glob('PRODUCTION_CANDIDATE_SUITE_*.json'):add(path,'candidate readiness evidence')
 for name in ('sample_parity_receipt.json','edge_parity_receipt.json','hmm_evidence_receipt.json','five_stress_receipt.json','five_realtime_receipt.json','source_tests_v2_receipt.json','pilot_entry_tests_v9_receipt.json','targeted_cases_receipt.json','storage_baseline_receipt.json','storage_baseline_audit.json','vendor_binding.json','space_budget.json','pilot','logs','production'):
  add(root/name,'live standby prerequisite or state')
 state=json.loads((root/'production/standby_supervisor.json').read_bytes());folder=Path(state.get('folder','')).absolute()
 if folder.parent!=root/'production' or folder.resolve()!=folder or folder.is_symlink():raise ValueError('unexpected standby folder')
 add(folder,'live data-only standby state')
 for path in (ex/'gate_moe_forward',ex/'gate_moe_forward_expanded',ex/'solana_research_publisher',ex/'macrohft_benchmark'):add(path,'protected existing service or environment')
 return protected,state

def conflicts(targets,protected):
 out={}
 for target in targets:
  p=Path(target).absolute().resolve();hits={str(path):sorted(reasons) for path,reasons in protected.items() if p==path or p in path.parents or path in p.parents and path.is_dir()}
  if hits:out[str(p)]=hits
 return out

def active(state):
 pid=state.get('supervisor_pid')
 if type(pid) is not int or pid<=0:raise ValueError('supervisor identity unavailable')
 first=service_identity.proc_identity(pid);args=first.get('args',[])
 if first.get('uid')!=os.getuid() or first.get('state') not in ('R','S','D','I') or not args or Path(args[-1]).name!='standby_supervisor.py':raise ValueError('supervisor process identity unconfirmed')
 second=service_identity.proc_identity(pid)
 if any(first.get(k)!=second.get(k) for k in ('pid','ticks','uid','cwd','args')):raise ValueError('supervisor identity changed')
 return {'pid':pid,'start_ticks':first['ticks'],'status':'active'}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('paths',nargs='+',type=Path);args=p.parse_args();protected,state=bindings();supervisor=active(state);hits=conflicts(args.paths,protected)
 print(json.dumps({'status':'blocked_live_dependency' if hits else 'no_known_live_dependency_match_only','supervisor':supervisor,'conflicts':hits,'limitations':['Read-only precaution; not permission to edit other files.','Dynamic or transitive dependencies may be absent from these declarations.','Never stop, restart or modify the protected services to bypass this check.']},indent=2,sort_keys=True));return 2 if hits else 0
if __name__=='__main__':sys.exit(main())
