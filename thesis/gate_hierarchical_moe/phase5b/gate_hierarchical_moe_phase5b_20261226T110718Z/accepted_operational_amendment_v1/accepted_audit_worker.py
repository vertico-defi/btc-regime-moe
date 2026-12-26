"""Audit preserved evidence and accepted inspection amendment before publication."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT/'phase5b_runner/src')]
import acceptance_guard,context5b,fit_stage5b,store5b

def read(path,status):
    x=json.loads((ROOT/path).read_text())
    if x.get('status')!=status:raise ValueError('unexpected evidence status: '+path)
    return x
def main():
    ctx=context5b.Context();fits=fit_stage5b.FitStages(ROOT,ctx.guard);fits._verify_design();design=fits.design_sha
    acceptance_guard.check_inspector(ROOT/'CODE_MANIFEST.json',ROOT/'phase5b_runner/src/inspect5b.py',HERE/'OPERATIONAL_AMENDMENT_ACCEPTED.json',HERE/'INSPECTION_ADDENDUM_VERIFIED.json')
    approved=read('amendments/diagnostic_v1/OPERATIONAL_AMENDMENT_ACCEPTED.json','accepted_operational_deviation')
    for key,path in [('proposal_sha256','amendments/diagnostic_v1/OPERATIONAL_AMENDMENT_PROPOSAL.md'),('filters_evidence_sha256','amendments/diagnostic_v1/INSPECTION_FILTERS_VERIFIED.json'),('frozen_design_sha256','DESIGN_FROZEN.json'),('frozen_code_manifest_sha256','CODE_MANIFEST.json'),('original_launcher_sha256','phase5b_runner/launch.sh')]:
        if approved[key]!=fit_stage5b.bytes_sha(ROOT/path):raise ValueError('approval dependency changed: '+path)
    required={'receipts/AUTHENTICATED.json':'pass_authenticated_inputs','receipts/parent_preflight.json':'pass_parent_provenance_and_control_only','receipts/feature_audit.json':'pass_independent_feature_samples','receipts/label_audit.json':'pass_bounded_label_audits','receipts/tests/RESULT.json':'pass_guarded_automated_tests','receipts/rehearsal.json':'pass_connected_synthetic_rehearsal','receipts/legacy_accounts.json':'pass_18_inherited_accounts','receipts/annual/ALL_VERIFIED.json':'verified','pilot/INTEGRATED_VERIFIED.json':'pass_real_integrated_pilot','pilot/RECOVERY_VERIFIED.json':'pass_real_recovery','SCIENCE_COMPLETE.json':'pass_scientific_completion','GITHUB_VERIFIED.json':'pass','amendments/diagnostic_v1/INSPECTION_ADDENDUM_VERIFIED.json':'pass_additive_production_inspector','amendments/diagnostic_v1/INSPECTION_FILTERS_VERIFIED.json':'pass_additive_inspector_filters','amendments/diagnostic_v1/SELECTION_ADDENDUM_V2_VERIFIED.json':'pass_independent_selection_and_partial_diagnostics','amendments/diagnostic_v1/SUPPORT_OFFLINE_VERIFIED.json':'pass_additive_offline_support','amendments/diagnostic_v1/ARCHIVE_ADDENDUM_V6_VERIFIED.json':'pass_additive_archive_checks_acceptance_pending','amendments/diagnostic_v1/ACCEPTED_THESIS_VERIFIED.json':'pass_additive_accepted_thesis'}
    evidence={p:read(p,s) for p,s in required.items()}; science=evidence['SCIENCE_COMPLETE.json'];expected={'expert_fits':18,'allocation_fits':6,'calibrations':36,'new_annual_accounts':108,'inherited_annual_accounts':18,'annual_accounts':126,'linked_accounts':42,'daily_return_observations':46032,'contrasts':11,'intervals':33}
    if science['design_sha256']!=design or science['counts']!=expected:raise ValueError('scientific inventory')
    for name,want in science['files'].items():
        p=ROOT/name
        if p.is_symlink() or not p.is_file() or fit_stage5b.bytes_sha(p)!=want:raise ValueError('scientific file changed: '+name)
    oldlog=(HERE/'ORIGINAL_REVERIFY.log').read_text();i=oldlog.find('{');old,_=json.JSONDecoder().raw_decode(oldlog[i:])
    if old.get('status')!='pass_read_only_acceptance' or old.get('remote_checked') is not True or old.get('design_sha256')!=design:raise ValueError('original guarded reverification missing')
    archive=evidence['amendments/diagnostic_v1/ARCHIVE_ADDENDUM_V6_VERIFIED.json'];numeric=archive['baseline']
    if [numeric['annual_accounts'],numeric['linked_accounts'],numeric['daily_returns'],numeric['contrasts'],numeric['intervals']]!=[126,42,46032,11,33] or archive['support']['state_activation_support_records']!=1134 or archive['matches']['comparisons']!=90 or archive['score_reasons']['scoring_records']!=756:raise ValueError('independent archive audit inventory')
    p=HERE/'phase5b_expert_complementarity_review_small_diagnostic_v6.zip'
    if fit_stage5b.bytes_sha(p)!=archive['archive_sha256']:raise ValueError('addendum archive changed')
    text=(HERE/'accepted_thesis/operational_deviation.tex').read_text()
    if 'not satisfied' not in text or 'explicitly accepted' not in text:raise ValueError('deviation disclosure absent')
    receipt={'status':'pass_prepublication_amended_evidence_audit','design_sha256':design,'counts':expected,'evidence_sha256':{p:fit_stage5b.bytes_sha(ROOT/p) for p in required},'approval_sha256':fit_stage5b.bytes_sha(HERE/'OPERATIONAL_AMENDMENT_ACCEPTED.json'),'original_reverification_log_sha256':fit_stage5b.bytes_sha(HERE/'ORIGINAL_REVERIFY.log'),'scientific_file_count':len(science['files']),'original_prefreeze_requirement':'not satisfied; inspection-only deviation accepted','remaining':'Final amended archive and remote publication verification'}
    store5b.put_once(HERE/'PREPUBLICATION_AUDIT.json',(json.dumps(receipt,sort_keys=True,indent=2)+'\n').encode());print(json.dumps(receipt,sort_keys=True),flush=True)
if __name__=='__main__':main()
