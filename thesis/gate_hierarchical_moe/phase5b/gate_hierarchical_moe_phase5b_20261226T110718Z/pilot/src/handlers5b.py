"""Bind every registered production callback before dispatching any stage."""
import core_stage5b,initial5b,publication_stage5b,rehearsal5b,stageplan5b
def build(root,context):
 initial=initial5b.Initial(root,context.guard);core=core_stage5b.CoreStages(root,context.guard);rehearsal=rehearsal5b.Rehearsal(root,context.guard);publication=publication_stage5b.Publication(root,context,core);providers=(initial,core,rehearsal,publication);handlers={}
 for provider in providers:
  for op,fn in provider.handlers().items():
   if op in handlers:raise ValueError('duplicate production stage handler')
   handlers[op]=fn
 if set(handlers)!=stageplan5b.OPS:raise ValueError('incomplete production stage handlers: '+str(sorted(stageplan5b.OPS-set(handlers))))
 def check(step,prior):
  owners=[p for p in providers if step.op in p.handlers()]
  if len(owners)!=1:raise ValueError('stage verifier ownership')
  return owners[0].check(step,prior)
 return handlers,check
