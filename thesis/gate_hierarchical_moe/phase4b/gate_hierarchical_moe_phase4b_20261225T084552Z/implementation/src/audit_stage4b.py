"""Read-only hash-bound audit of completed stages; never rerun science.

The science receipt is created only after the production scientific validators
pass. It pins every prior stage receipt, whose dependency chain and artifacts
are rechecked here. This is used for final and Git-only re-verification, never
as a substitute for the real scientific checks during initial execution.
"""
from pathlib import Path
import receipt4b,stageplan
from initial_stage_handlers4b import read

EXPECTED={'upstream_packages':9,'cells':27,'gates':108,'slopes':108,'annual':108,'inherited_annual':36,'new_annual':72,'linked':36,'daily':39456,'contrasts':20,'intervals':60}

def check(root,step,prior):
 root=Path(root).resolve(strict=True);science=read(root/'SCIENCE_COMPLETE.json')
 if science.get('status')!='pass' or science.get('counts')!=EXPECTED or not isinstance(science.get('files'),dict):raise ValueError('missing or invalid scientific commitment')
 for name,key in (('DESIGN_FROZEN.json','design_sha256'),('CONFIG_FROZEN.json','config_sha256'),('pilot/INTEGRATED_VERIFIED.json','pilot_sha256')):
  if receipt4b.sha(root/name)!=science.get(key):raise ValueError('scientific dependency changed '+name)
 def semantic(s,payload,r):
  # The science commitment authenticates all previously scientifically
  # verified stage receipts. Generic receipt verification also rehashes every
  # stage artifact and checks the full ordered dependency chain.
  index=next(i for i,x in enumerate(stageplan.PLAN) if x.name==s.name)
  science_index=next(i for i,x in enumerate(stageplan.PLAN) if x.op=='science')
  rel='receipts/stages/'+s.name+'.json'
  if index<science_index:
   if science['files'].get(rel)!=receipt4b.sha(r/rel):raise ValueError('scientifically verified stage changed '+s.name)
  elif s.op=='science':
   if payload['artifacts'].get('SCIENCE_COMPLETE.json',{}).get('sha256')!=receipt4b.sha(r/'SCIENCE_COMPLETE.json'):raise ValueError('science stage binding')
  elif s.op=='archive':
   a=read(r/'ARCHIVE_VERIFIED.json')
   if a.get('status')!='pass' or a.get('science_sha256')!=receipt4b.sha(r/'SCIENCE_COMPLETE.json'):raise ValueError('archive stage binding')
  elif s.op=='verify_archive':
   a=read(r/'ARCHIVE_RECHECK.json')
   if a.get('status')!='pass' or a.get('science_sha256')!=receipt4b.sha(r/'SCIENCE_COMPLETE.json') or a.get('archive_receipt_sha256')!=receipt4b.sha(r/'ARCHIVE_VERIFIED.json'):raise ValueError('archive recheck binding')
  elif s.op=='queue_final_results':
   q=read(r/'publication/queue/final_results.json')
   if q.get('stage')!='final_results' or q.get('design_sha256')!=science['design_sha256'] or q.get('science_sha256')!=receipt4b.sha(r/'SCIENCE_COMPLETE.json') or q.get('archive_receipt_sha256')!=receipt4b.sha(r/'ARCHIVE_VERIFIED.json'):raise ValueError('final publication request binding')
  elif s.op=='verify_publication':
   q=read(r/'GITHUB_VERIFIED.json')
   if q.get('status')!='pass' or q.get('branch')!='main':raise ValueError('publication receipt binding')
  else:raise ValueError('unsupported post-science audit '+s.name)
 return receipt4b.read_verified(root,step,prior,scientific_check=semantic)

def preceding(root,stop_op):
 prior={}
 for step in stageplan.PLAN:
  if step.op==stop_op:return prior
  value=check(root,step,prior)
  if not isinstance(value,str) or len(value)!=64:raise ValueError('missing audited stage '+step.name)
  prior[step.name]=value
 raise ValueError('unregistered stop stage '+stop_op)
