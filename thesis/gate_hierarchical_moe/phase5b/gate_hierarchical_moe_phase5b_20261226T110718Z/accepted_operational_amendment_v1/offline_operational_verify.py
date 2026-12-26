"""Verify accepted inspection amendment against archived frozen evidence."""
import hashlib,json,sys
from pathlib import Path
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def main():
    if len(sys.argv)!=2:raise ValueError('usage: offline_operational_verify.py REVIEW_ROOT')
    root=Path(sys.argv[1]);a=root/'amendment_v1';approval=json.loads((a/'OPERATIONAL_AMENDMENT_ACCEPTED.json').read_text());evidence=json.loads((a/'INSPECTION_ADDENDUM_VERIFIED.json').read_text());filters=json.loads((a/'INSPECTION_FILTERS_VERIFIED.json').read_text());manifest=json.loads((root/'CODE_MANIFEST.json').read_text());proposal=(a/'OPERATIONAL_AMENDMENT_PROPOSAL.md').read_text()
    checks={'proposal_sha256':sha(a/'OPERATIONAL_AMENDMENT_PROPOSAL.md'),'evidence_sha256':sha(a/'INSPECTION_ADDENDUM_VERIFIED.json'),'filters_evidence_sha256':sha(a/'INSPECTION_FILTERS_VERIFIED.json'),'frozen_design_sha256':sha(root/'DESIGN_FROZEN.json'),'frozen_code_manifest_sha256':sha(root/'CODE_MANIFEST.json'),'original_launcher_sha256':sha(root/'source/launch.sh')}
    if approval.get('status')!='accepted_operational_deviation' or any(approval.get(k)!=v for k,v in checks.items()):raise ValueError('approval evidence mismatch')
    if manifest.get('src/inspect5b.py')!=sha(root/'source/inspect5b.py') or manifest.get('launch.sh')!=sha(root/'source/launch.sh'):raise ValueError('frozen inspector mismatch')
    if evidence.get('status')!='pass_additive_production_inspector' or evidence.get('count')!=1 or filters.get('status')!='pass_additive_inspector_filters' or filters.get('reserved_timestamp')!='rejected before data access':raise ValueError('inspection checks incomplete')
    if {r['case'] for r in filters['cases'] if r['status']=='pass' and r['rows']==1}!={'timestamp','abstention','blocked'}:raise ValueError('inspection filter coverage')
    for name in ('inspect.sh','inspect_guarded.py','inspect_worker.py'):
        if sha(a/name) not in proposal:raise ValueError('supported launcher hash missing from proposal')
    if 'not satisfied' not in approval.get('scope_limit',''):raise ValueError('prefreeze deviation not disclosed')
    print(json.dumps({'status':'pass_portable_operational_amendment','original_prefreeze_requirement':'not satisfied; deviation explicitly accepted','supported_entry_point':approval['supported_entry_point'],'private_evidence_limit':'Individual account records are not included.'},sort_keys=True))
if __name__=='__main__':main()
