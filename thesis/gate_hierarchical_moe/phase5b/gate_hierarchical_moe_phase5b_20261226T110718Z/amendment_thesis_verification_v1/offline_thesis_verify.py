"""Compile the archived diagnostic thesis addendum in an isolated workspace."""
import json,subprocess,sys,tempfile
from pathlib import Path

def main():
    if len(sys.argv)!=2: raise ValueError('usage: offline_thesis_verify.py SECTION_TEX')
    section=Path(sys.argv[1]).read_text(encoding='utf-8')
    if '\\section{' not in section or '\\begin{table}' not in section:raise ValueError('missing thesis content')
    with tempfile.TemporaryDirectory(prefix='phase5b-tex-') as name:
        root=Path(name);(root/'section.tex').write_text(section,encoding='utf-8');(root/'main.tex').write_text('\\documentclass{article}\n\\usepackage[margin=1in]{geometry}\n\\begin{document}\n\\input{section.tex}\n\\end{document}\n',encoding='utf-8')
        p=subprocess.run(['pdflatex','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','main.tex'],cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
        if p.returncode or not (root/'main.pdf').is_file():raise RuntimeError('isolated thesis compilation failed: '+p.stdout[-4000:])
        if 'Overfull \\hbox' in p.stdout or 'Overfull \\vbox' in p.stdout:raise ValueError('thesis has overfull boxes')
        print(json.dumps({'status':'pass_additive_thesis_recompile','shell_escape':'disabled','overfull_boxes':'none','pdf_bytes':(root/'main.pdf').stat().st_size},sort_keys=True))
if __name__=='__main__':main()
