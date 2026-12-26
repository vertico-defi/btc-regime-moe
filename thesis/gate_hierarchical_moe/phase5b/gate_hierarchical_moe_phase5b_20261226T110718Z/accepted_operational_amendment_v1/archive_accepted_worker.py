"""Create and verify an additive compact archive without replacing the original."""
import io,json,stat,subprocess,sys,tempfile,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'phase5b_runner/src'))
import archive5b,context5b,fit_stage5b,store5b

def main():
    ctx=context5b.Context();fits=fit_stage5b.FitStages(ROOT,ctx.guard);fits._verify_design();design=fits.design_sha
    original=ROOT/'phase5b_expert_complementarity_review_small.zip'; origverify=json.loads((ROOT/'ARCHIVE_VERIFIED.json').read_text())
    if origverify['archive_sha256']!=fit_stage5b.bytes_sha(original) or origverify['status']!='pass_independent_archive_verification':raise ValueError('original archive identity')
    with tempfile.TemporaryDirectory(prefix='phase5b-archive-amendment-',dir=ROOT/'tmp') as td:
        td=Path(td);check=td/'original';check.mkdir();archive5b._safe_extract(original,check)
        with zipfile.ZipFile(original) as z:files={n:z.read(n) for n in z.namelist() if n!='MANIFEST.json'}
        additions=['ACCEPTANCE_AUDIT.md','ACCEPTANCE_CHECK_PENDING.md','OPERATIONAL_AMENDMENT_PROPOSAL.md','PROGRESS_V2.md','PROGRESS_V3.md','REPORT_ADDENDUM.md','thesis_addendum.tex','thesis_addendum.pdf','offline_thesis_verify.py','report_summary.json','report_addendum_worker.py','diagnostic_addendum.py','test_diagnostic_addendum.py','worker.py','verify_addendum_worker.py','support_evidence_worker.py','offline_support_verify.py','support_offline_worker.py','score_reasons_worker.py','test_score_reasons.py','missing_score_reasons.json','state_and_pair_addendum.json','DIAGNOSTICS_ADDENDUM_VERIFIED.json','SUPPORT_OFFLINE_VERIFIED.json','INSPECTION_ADDENDUM_VERIFIED.json','INSPECTION_FILTERS_VERIFIED.json','inspect.sh','inspect_worker.py','inspect_guarded.py','inspect_additional_tests.py','inspection_verify_worker.py','acceptance_guard.py','test_acceptance_guard.py','guarded.py','archive_addendum_worker.py','match_evidence_worker.py','offline_match_verify.py','match_sufficient.json','support_sufficient/arrays.npz','support_sufficient/COMMIT.json','support_sufficient/binding.json']
        additions += ['verify_selection_v2.py','SELECTION_ADDENDUM_V2_VERIFIED.json','offline_score_reasons_verify.py','OPERATIONAL_AMENDMENT_ACCEPTED.json','ACCEPTED_THESIS_VERIFIED.json','PREPUBLICATION_AUDIT.json','offline_operational_verify.py','offline_accepted_thesis_verify.py','accepted_audit_worker.py','prepare_accepted_worker.py','archive_accepted_worker.py','accepted_thesis/main.tex','accepted_thesis/phase5b.tex','accepted_thesis/diagnostic_addendum.tex','accepted_thesis/operational_deviation.tex','accepted_thesis/phase5b_amended.pdf','accepted_thesis/OPERATIONAL_REPORT.md']
        for n in additions:
            p=HERE/n
            if p.is_symlink() or not p.is_file():raise ValueError('missing or unsafe amendment input '+n)
            key='amendment_v1/'+n
            if key in files:raise ValueError('duplicate archive member')
            files[key]=p.read_bytes()
        files['README.md']+=b'\n\nThis archive includes the expressly accepted inspection-only operational deviation and additive diagnostics. Earlier audit documents record the prior pending state; see amendment_v1/OPERATIONAL_AMENDMENT_ACCEPTED.json and accepted_thesis/OPERATIONAL_REPORT.md for the accepted state. The original pre-freeze inspection requirement was not satisfied. Run the independent support, matching, score-reason, operational and amended-thesis verifiers under amendment_v1.\n'
        manifest={'schema':'phase5b-review-manifest-v1','members':{n:{'bytes':len(v),'sha256':store5b.sha(v)} for n,v in sorted(files.items())}};files['MANIFEST.json']=store5b.encode(manifest)
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9,allowZip64=True) as z:
            for name,data in sorted(files.items()):
                info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.create_system=3;info.external_attr=(stat.S_IFREG|0o600)<<16;z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
        accepted=HERE/'accepted';accepted.mkdir(mode=0o700,exist_ok=True);target=accepted/'phase5b_expert_complementarity_review_small.zip';store5b.put_once(target,out.getvalue())
        extracted=td/'review';extracted.mkdir();count=archive5b._safe_extract(target,extracted)
        home=Path.home();venv=home/'.venvs/btc-spot-experts';conda=home/'miniconda3/envs/signlang'
        prefix=['bwrap','--unshare-all','--die-with-parent','--ro-bind','/usr','/usr','--ro-bind','/bin','/bin','--ro-bind','/lib','/lib','--ro-bind','/lib64','/lib64','--ro-bind','/etc','/etc','--dir','/var','--dir','/var/lib','--ro-bind','/var/lib/texmf','/var/lib/texmf','--dir','/home','--dir',str(home),'--dir',str(home/'.venvs'),'--ro-bind',str(venv),str(venv),'--dir',str(home/'miniconda3'),'--dir',str(home/'miniconda3/envs'),'--ro-bind',str(conda),str(conda),'--ro-bind',str(extracted),'/review','--tmpfs','/tmp','--proc','/proc','--dev','/dev','--chdir','/review','--setenv','HOME','/tmp','--setenv','PATH','/usr/bin:/bin','--',str(venv/'bin/python'),'-I','-B']
        def verify(args):
            p=subprocess.run(prefix+args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=900)
            if p.returncode:raise RuntimeError('independent amended archive check failed: '+p.stderr[-5000:]+' '+p.stdout[-2000:])
            return json.loads([x for x in p.stdout.splitlines() if x.strip()][-1])
        baseline=verify(['/review/verify/offline_verify5b.py','/review'])
        support=verify(['/review/amendment_v1/offline_support_verify.py','/review/amendment_v1/state_and_pair_addendum.json','/review/amendment_v1/support_sufficient/arrays.npz'])
        matches=verify(['/review/amendment_v1/offline_match_verify.py','/review/amendment_v1/match_sufficient.json','/review/review/tables/diagnostics.json'])
        thesis=verify(['/review/amendment_v1/offline_thesis_verify.py','/review/amendment_v1/thesis_addendum.tex'])
        reasons=verify(['/review/amendment_v1/offline_score_reasons_verify.py','/review/review/tables/predictive_scores.json','/review/amendment_v1/missing_score_reasons.json'])
        operational=verify(['/review/amendment_v1/offline_operational_verify.py','/review'])
        amended_thesis=verify(['/review/amendment_v1/offline_accepted_thesis_verify.py','/review'])
        if baseline.get('status')!='pass_independent_offline_review' or baseline.get('intervals')!=33 or support.get('status')!='pass_independent_support_reconstruction' or support.get('injected_support_fault')!='rejected' or matches.get('status')!='pass_independent_match_sufficient' or matches.get('injected_match_fault')!='rejected' or thesis.get('status')!='pass_additive_thesis_recompile' or reasons.get('status')!='pass_independent_missing_score_reasons' or reasons.get('injected_reason_fault')!='rejected' or operational.get('status')!='pass_portable_operational_amendment' or amended_thesis.get('status')!='pass_amended_thesis_recompile':raise ValueError('amended archive checks incomplete')
    receipt={'status':'pass_independent_accepted_archive','design_sha256':design,'original_archive_sha256':origverify['archive_sha256'],'archive_sha256':fit_stage5b.bytes_sha(target),'bytes':target.stat().st_size,'members':count,'crc':'pass','safe_paths':'pass','manifest':'pass','network_isolation':'bwrap-unshare-all','project_mount':'absent','baseline':baseline,'support':support,'matches':matches,'thesis':thesis,'score_reasons':reasons,'operational':operational,'amended_thesis':amended_thesis,'limits':'Original pre-freeze inspection requirement was not satisfied; inspection-only deviation expressly accepted. Archive excludes raw observations, models and individual records.'}
    store5b.put_once(HERE/'ACCEPTED_ARCHIVE_VERIFIED.json',(json.dumps(receipt,sort_keys=True,indent=2)+'\n').encode());print(json.dumps(receipt,sort_keys=True),flush=True)
if __name__=='__main__':main()
