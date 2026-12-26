"""Additive report of independently checked state diagnostic results."""
import json,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'phase5b_runner/src'))
import context5b,fit_stage5b,store5b

def mean(v):return sum(v)/len(v) if v else None
def main():
    ctx=context5b.Context();fits=fit_stage5b.FitStages(ROOT,ctx.guard);fits._verify_design();design=fits.design_sha
    doc=json.loads((HERE/'state_and_pair_addendum.json').read_text()); diag=json.loads((ROOT/'review/tables/diagnostics.json').read_text())
    evidence=json.loads((HERE/'DIAGNOSTICS_ADDENDUM_VERIFIED.json').read_text()); portable=json.loads((HERE/'SUPPORT_OFFLINE_VERIFIED.json').read_text())
    if doc['design_sha256']!=design or evidence['status']!='pass_independent_partial_diagnostics' or portable['status']!='pass_additive_offline_support' or evidence['addendum_sha256']!=fit_stage5b.bytes_sha(HERE/'state_and_pair_addendum.json'):raise ValueError('missing addendum verification')
    lines=['# Phase 5B — diagnostic addendum','', 'The original report and frozen scientific results are unchanged. This additive note provides the previously missing state-weighted evaluation rankings, pairwise jointly-active performance and portable support reconstruction.', '', 'The broader B window is an expert diagnostic and is not independent validation for the B-fitted allocation or preselected policy. Posterior mass is fractional and does not represent independent observations.', '', '| Fold | High-volatility state | Short supported | Broad supported | Mean short screened-hit mass | Mean broad screened-hit mass | States jointly supported by both windows and evaluation |','|---:|---:|---|---|---:|---:|---|']
    tex=[r'\section{Supplementary regime and complementarity diagnostics}',r'The broad purged B window is an expert diagnostic, not independent validation for the B-fitted allocations. Posterior masses are fractional. The following table reports fold-specific highest-volatility states and screened-hit coverage averaged over the three upstream seeds.',r'\begin{table}[htbp]\centering\small\begin{tabular}{rrrrrr}\hline',r'Fold & State & Short support & Broad support & Short mass & Broad mass \\ \hline']
    details=[]
    for fold in (1,2,3):
        old=[c for c in diag['cells'] if c['fold']==fold];new=[c for c in doc['cells'] if c['fold']==fold];h=old[0]['highest_volatility']['state']
        short=mean([c['window_coverage']['short']['new']['observed_hits']['selection_mass_share'] for c in old]);broad=mean([c['window_coverage']['broad']['new']['observed_hits']['selection_mass_share'] for c in old]);ss=all(h in c['window_coverage']['short']['new']['supported_states'] for c in old);bs=all(h in c['window_coverage']['broad']['new']['supported_states'] for c in old)
        common=set.intersection(*[{r['state'] for r in c['subsets']['own_p20_hits']['state_evaluation'] if r['common_window_support']} for c in new]); shared=','.join(map(str,sorted(common))) or 'none'
        lines.append(f'| {fold} | {h} | {ss} | {bs} | {short:.4f} | {broad:.4f} | {shared} |')
        tex.append(f'{fold} & {h} & {str(ss)} & {str(bs)} & {short:.4f} & {broad:.4f} '+r'\\')
        details.append({'fold':fold,'highest_volatility_state':h,'short_supported':ss,'broad_supported':bs,'short_screen_mass_mean':short,'broad_screen_mass_mean':broad,'common_supported_states_all_seeds':sorted(common)})
    lines += ['', 'The complete state-by-state evaluation rankings, active supports and jointly-active pair losses are in `state_and_pair_addendum.json`. The separate `support_sufficient/arrays.npz` contains aggregate date-level posterior masses and can be verified without access to the project. Individual observations and trades are excluded.', '', 'Acceptance remains pending: the original inspection launcher fails in isolated mode; the separate guarded inspector is verified, but a formal operational amendment and a revised independently verified archive are still required.']
    tex += [r'\hline\end{tabular}\caption{Fold-specific high-volatility support and posterior-mass coverage.}\end{table}',r'Expert-state ranks and jointly active pair scores are reported separately for all observed hits, the own p20 screen, and the common p20 intersection. Agreement produced by exact neutral predictions is not treated as evidence of complementary skill. Results are retrospective and gross of transaction costs.']
    store5b.put_once(HERE/'REPORT_ADDENDUM.md',('\n'.join(lines)+'\n').encode()); store5b.put_once(HERE/'thesis_addendum.tex',('\n'.join(tex)+'\n').encode());store5b.put_once(HERE/'report_summary.json',(json.dumps(details,sort_keys=True,indent=2)+'\n').encode())
    with tempfile.TemporaryDirectory(prefix='phase5b-addendum-tex-',dir=ROOT/'tmp') as td:
        td=Path(td);(td/'section.tex').write_text('\n'.join(tex)+'\n');(td/'main.tex').write_text('\\documentclass{article}\n\\usepackage[margin=1in]{geometry}\n\\begin{document}\n\\input{section.tex}\n\\end{document}\n')
        p=subprocess.run(['pdflatex','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','main.tex'],cwd=td,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
        if p.returncode:raise RuntimeError('addendum LaTeX compilation failed: '+p.stdout[-5000:])
        store5b.put_once(HERE/'thesis_addendum.pdf',(td/'main.pdf').read_bytes())
    print(json.dumps({'status':'pass_additive_report','design_sha256':design,'report_sha256':fit_stage5b.bytes_sha(HERE/'REPORT_ADDENDUM.md'),'pdf_sha256':fit_stage5b.bytes_sha(HERE/'thesis_addendum.pdf')}),flush=True)
if __name__=='__main__':main()
