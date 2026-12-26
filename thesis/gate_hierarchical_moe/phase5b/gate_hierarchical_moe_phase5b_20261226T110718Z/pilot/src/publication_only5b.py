"""Retry pending Git delivery without rerunning scientific operations."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import fit_stage5b,handlers5b,receipt5b,stageplan5b
from context5b import Context

def main():
 ctx=Context();science=json.loads((ROOT/'SCIENCE_COMPLETE.json').read_text());archive=json.loads((ROOT/'ARCHIVE_VERIFIED.json').read_text())
 if science.get('status')!='pass_scientific_completion' or archive.get('status')!='pass_independent_archive_verification' or archive.get('archive_sha256')!=fit_stage5b.bytes_sha(ROOT/'phase5b_expert_complementarity_review_small.zip'):raise ValueError('verified science and archive required for publication retry')
 for name,want in science['files'].items():
  if fit_stage5b.bytes_sha(ROOT/name)!=want:raise ValueError('scientific evidence changed '+name)
 handlers,check=handlers5b.build(ROOT,ctx);prior={}
 for step in stageplan5b.PLAN:
  if step.op in ('verify_publication','verify_final'):
   digest=check(step,prior)
   if digest is None:handlers[step.op](step,prior);digest=check(step,prior)
  else:
   # Scientific stage receipts were sealed in SCIENCE_COMPLETE; recheck every
   # receipt's bytes, dependencies and artifacts without invoking its handler.
   digest=receipt5b.read_verified(ROOT,step,prior,scientific_check=lambda *_:None)
  if not isinstance(digest,str) or len(digest)!=64:raise ValueError('missing publication dependency '+step.name)
  prior[step.name]=digest
 print(json.dumps(json.loads((ROOT/'PHASE5B_COMPLETE.json').read_text()),sort_keys=True))
if __name__=='__main__':main()
