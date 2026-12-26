"""Read-only acceptance audit of science, archive, publication and guard."""
import json
from pathlib import Path
import annual_lock5b,archive5b,fit_stage5b,publish5b,report5b

def _read(p):
 p=Path(p).absolute()
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing verification input')
 return json.loads(p.read_text())
def verify(root,guard,*,check_remote=True):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 fits=fit_stage5b.FitStages(root,guard);fits._verify_design();design=fits.design_sha;science=_read(root/'SCIENCE_COMPLETE.json');archive=_read(root/'ARCHIVE_VERIFIED.json');github=_read(root/'GITHUB_VERIFIED.json')
 expected={'expert_fits':18,'allocation_fits':6,'calibrations':36,'new_annual_accounts':108,'inherited_annual_accounts':18,'annual_accounts':126,'linked_accounts':42,'daily_return_observations':46032,'contrasts':11,'intervals':33}
 if science.get('status')!='pass_scientific_completion' or science.get('design_sha256')!=design or science.get('counts')!=expected or archive.get('status')!='pass_independent_archive_verification' or archive.get('design_sha256')!=design or github.get('status')!='pass' or github.get('branch')!='main':raise ValueError('scientific, archive or GitHub acceptance missing')
 for name,want in science['files'].items():
  rel=Path(name)
  if rel.is_absolute() or '..' in rel.parts or fit_stage5b.bytes_sha(root/rel)!=want:raise ValueError('scientific evidence changed '+name)
 annual_lock5b.verify(root,design,guard);report5b.verify(root,design,guard);archive5b.verify(root,design,guard,readonly=True)
 if check_remote:
  for stage in publish5b.STAGES:
   if not (root/'publication/snapshots'/stage).is_dir() or not (root/'publication'/f'{stage}_allowlist.json').is_file():raise ValueError('missing immutable publication snapshot')
  publish5b.verify_all(root,guard_check=guard,readonly=True)
 from supervisor5b import StrictProbe
 sample=StrictProbe(root,root.parent).read()
 if sample.get('alerts') or sample.get('warnings'):raise RuntimeError('live resource protection not currently confirmed: '+str(sample.get('alerts')))
 return {'status':'pass_read_only_acceptance','design_sha256':design,'science_sha256':fit_stage5b.bytes_sha(root/'SCIENCE_COMPLETE.json'),'archive_receipt_sha256':fit_stage5b.bytes_sha(root/'ARCHIVE_VERIFIED.json'),'github_receipt_sha256':fit_stage5b.bytes_sha(root/'GITHUB_VERIFIED.json'),'counts':expected,'guard_sample':sample,'remote_checked':check_remote}
