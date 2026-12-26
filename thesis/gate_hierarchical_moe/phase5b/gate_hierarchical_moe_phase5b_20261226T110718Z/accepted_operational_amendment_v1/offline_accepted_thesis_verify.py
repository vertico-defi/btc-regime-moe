"""Recompile the amended full thesis disclosure in isolated temporary space."""
import json,shutil,subprocess,sys,tempfile
from pathlib import Path
def main():
    if len(sys.argv)!=2:raise ValueError('usage: offline_accepted_thesis_verify.py REVIEW_ROOT')
    root=Path(sys.argv[1]);src=root/'amendment_v1/accepted_thesis'
    if 'not satisfied' not in (src/'operational_deviation.tex').read_text():raise ValueError('deviation disclosure missing')
    with tempfile.TemporaryDirectory(prefix='phase5b-amended-thesis-') as name:
        tmp=Path(name);th=tmp/'thesis';th.mkdir();fig=tmp/'figures';fig.mkdir()
        for n in ('main.tex','phase5b.tex','diagnostic_addendum.tex','operational_deviation.tex'):shutil.copyfile(src/n,th/n)
        for p in (root/'review/figures').glob('*.pdf'):shutil.copyfile(p,fig/p.name)
        p=subprocess.run(['pdflatex','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','main.tex'],cwd=th,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
        if p.returncode or not (th/'main.pdf').exists():raise RuntimeError('amended thesis compile failed: '+p.stdout[-5000:])
        if 'Overfull \\hbox' in p.stdout or 'Overfull \\vbox' in p.stdout:raise ValueError('overfull thesis layout')
        print(json.dumps({'status':'pass_amended_thesis_recompile','shell_escape':'disabled','overfull_boxes':'none','pdf_bytes':(th/'main.pdf').stat().st_size},sort_keys=True))
if __name__=='__main__':main()
