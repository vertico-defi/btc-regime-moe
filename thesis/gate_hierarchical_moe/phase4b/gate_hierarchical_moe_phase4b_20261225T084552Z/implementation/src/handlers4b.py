"""Bind only complete, real Phase 4B stage handlers; refuse partial dispatch."""
from pathlib import Path
import importlib
import stageplan

# Extension modules expose OPS and build(root, context, core)->(handlers,check).
# Each check must validate existing artifact bytes and scientific dependencies.
EXTENSIONS=('rehearsal_stage_handlers4b','lifecycle4b','evaluation_stage_handlers4b','review_stage_handlers4b','publication_stage_handlers4b')
BASE={'authenticate','inherit','diagonal_control','gate','forecast','annual'}

def registrations():
 ops=set(BASE);modules=[];root=Path(__file__).resolve().parent
 for name in EXTENSIONS:
  path=root/(name+'.py')
  if not path.exists():continue
  if path.is_symlink() or path.resolve()!=path:raise ValueError('unsafe stage provider '+name)
  module=importlib.import_module(name);new=set(getattr(module,'OPS',()))
  if not new or ops&new or not new<=stageplan.OPS or not callable(getattr(module,'build',None)):raise ValueError('invalid stage provider '+name)
  ops.update(new);modules.append((module,new))
 return ops,modules

def require_complete():
 ops,_=registrations();missing=stageplan.OPS-ops
 if missing:raise RuntimeError('scientific stage handlers not yet implemented: '+', '.join(sorted(missing)))
 if ops!=stageplan.OPS:raise ValueError('unregistered scientific stage handler')
 return True

def build(root,context):
 ops,modules=registrations();missing=stageplan.OPS-ops
 if missing:raise RuntimeError('scientific stage handlers not yet implemented: '+', '.join(sorted(missing)))
 from initial_stage_handlers4b import Initial
 from core_stage_handlers4b import Core
 initial=Initial(root,context);core=Core(root,context)
 context.initial=initial;context.core=core
 handlers={name:getattr(initial,name) for name in ('authenticate','inherit','diagonal_control')}
 handlers.update({name:getattr(core,name) for name in ('gate','forecast','annual')})
 checks={name:initial.check for name in ('authenticate','inherit','diagonal_control')}
 checks.update({name:core.check for name in ('gate','forecast','annual')})
 for module,names in modules:
  if module.__name__=='review_stage_handlers4b':
   if not hasattr(context,'evaluation'):raise RuntimeError('review requires registered evaluation provider')
   h,c=module.build(root,context,core,context.evaluation)
  else:h,c=module.build(root,context,core)
  if set(h)!=names or not callable(c) or not all(callable(v) for v in h.values()):raise ValueError('invalid handler bindings '+module.__name__)
  handlers.update(h);checks.update({name:c for name in names})
 if set(handlers)!=stageplan.OPS or set(checks)!=stageplan.OPS:raise ValueError('incomplete scientific handler registry')
 def check(step,prior):return checks[step.op](step,prior)
 # Downstream scientific verification can re-run only validators for already
 # committed prior stages; it must not dispatch any handler.
 context.stage_check=check
 return handlers,check
