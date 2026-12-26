"""Prepare additive accepted-inspection documentation without altering the freeze."""
import json,shutil,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT/'phase5b_runner/src')]
import acceptance_guard,context5b,fit_stage5b,store5b

def main():
    ctx=context5b.Context();fits=fit_stage5b.FitStages(ROOT,ctx.guard);fits._verify_design();design=fits.design_sha
    approval=HERE/'OPERATIONAL_AMENDMENT_ACCEPTED.json';evidence=HERE/'INSPECTION_ADDENDUM_VERIFIED.json'
    acceptance_guard.check_inspector(ROOT/'CODE_MANIFEST.json',ROOT/'phase5b_runner/src/inspect5b.py',approval,evidence)
    a=json.loads(approval.read_text()); filters=json.loads((HERE/'INSPECTION_FILTERS_VERIFIED.json').read_text());proposal=HERE/'OPERATIONAL_AMENDMENT_PROPOSAL.md'
    if a['proposal_sha256']!=fit_stage5b.bytes_sha(proposal) or a['filters_evidence_sha256']!=fit_stage5b.bytes_sha(HERE/'INSPECTION_FILTERS_VERIFIED.json') or a['frozen_design_sha256']!=design or filters['status']!='pass_additive_inspector_filters':raise ValueError('operational acceptance evidence mismatch')
    doc=r'''\subsection{Inspection launcher operational deviation}
The original standalone historical inspection launcher was found, after the design freeze, to fail under isolated Python because its source directory was not on the import path. The required pre-freeze launcher test was therefore not satisfied. The researcher explicitly accepted this inspection-only timing deviation. A separate guarded launcher using the unchanged inspector was subsequently checked on committed annual evidence, including entry, exact-timestamp, abstention and blocked examples; reserved timestamps are rejected before data access. This operational amendment changes neither model fits nor forecasts, trading rules, inference, or the frozen scientific design.
'''
    out=HERE/'accepted_thesis';out.mkdir(mode=0o700,exist_ok=True)
    store5b.put_once(out/'operational_deviation.tex',doc.encode())
    store5b.put_once(out/'phase5b.tex',(ROOT/'review/thesis/phase5b.tex').read_bytes())
    store5b.put_once(out/'diagnostic_addendum.tex',(HERE/'thesis_addendum.tex').read_bytes())
    wrapper=r'''\documentclass{article}
\usepackage[margin=1in]{geometry}
\usepackage{graphicx}
\pdfinfoomitdate=1
\pdftrailerid{}
\begin{document}
\input{phase5b.tex}
\input{diagnostic_addendum.tex}
\input{operational_deviation.tex}
\end{document}
'''
    store5b.put_once(out/'main.tex',wrapper.encode())
    with tempfile.TemporaryDirectory(prefix='phase5b-accepted-tex-',dir=ROOT/'tmp') as td:
        td=Path(td);th=td/'thesis';th.mkdir();fig=td/'figures';fig.mkdir()
        for n in ('main.tex','phase5b.tex','diagnostic_addendum.tex','operational_deviation.tex'):shutil.copyfile(out/n,th/n)
        for p in (ROOT/'review/figures').glob('*.pdf'):shutil.copyfile(p,fig/p.name)
        p=subprocess.run(['pdflatex','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','main.tex'],cwd=th,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
        if p.returncode:raise RuntimeError('accepted thesis compile failed: '+p.stdout[-5000:])
        if 'Overfull \\hbox' in p.stdout or 'Overfull \\vbox' in p.stdout:raise ValueError('accepted thesis contains overfull box')
        store5b.put_once(out/'phase5b_amended.pdf',(th/'main.pdf').read_bytes())
    report='''# Phase 5B operational amendment\n\nThe original standalone inspection launcher failed under isolated Python. Its required pre-freeze test was not satisfied. The researcher explicitly accepted this inspection-only operational deviation and the separately guarded inspection launcher is the supported entry point. The original freeze, model fits, forecasts, trading, statistical comparisons and receipts remain unchanged. The guarded launcher was subsequently verified on committed annual evidence and rejected reserved timestamps before data access.\n\nSee the original report and diagnostic addendum for scientific results.\n'''
    store5b.put_once(out/'OPERATIONAL_REPORT.md',report.encode())
    files={p.name:fit_stage5b.bytes_sha(p) for p in sorted(out.iterdir()) if p.is_file()}
    receipt={'status':'pass_additive_accepted_thesis','design_sha256':design,'approval_sha256':fit_stage5b.bytes_sha(approval),'inspection_evidence_sha256':fit_stage5b.bytes_sha(evidence),'files':files,'original_prefreeze_requirement':'not satisfied; inspection-only deviation explicitly accepted','shell_escape':'disabled'}
    store5b.put_once(HERE/'ACCEPTED_THESIS_VERIFIED.json',(json.dumps(receipt,sort_keys=True,indent=2)+'\n').encode());print(json.dumps(receipt,sort_keys=True),flush=True)
if __name__=='__main__':main()
