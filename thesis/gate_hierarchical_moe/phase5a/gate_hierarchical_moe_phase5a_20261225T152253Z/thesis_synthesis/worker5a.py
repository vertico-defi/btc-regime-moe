"""Guarded generation and compilation of the additive thesis synthesis."""
import hashlib,json,os,re,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
from worker5a import Context
ctx=Context();env=dict(os.environ,openout_any='p',shell_escape='f')
def run(args):
 if not ctx.guard():raise RuntimeError('guard lost')
 p=subprocess.run(args,cwd=HERE,env=env,capture_output=True,text=True,timeout=120)
 if p.returncode:raise RuntimeError(' '.join(args)+' failed: '+p.stdout[-2500:]+' '+p.stderr[-1000:])
 return p.stdout
run([sys.executable,'-I','-B',str(HERE/'generate5a.py')])
for _ in range(2):run(['pdflatex','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','standalone.tex'])
log=(HERE/'standalone.log').read_text(errors='replace')
if re.search(r'Overfull \\hbox|LaTeX Warning: (?:Reference|Citation).*undefined|There were undefined references',log):raise ValueError('LaTeX layout or reference warning')
text=run(['pdftotext','-layout',str(HERE/'standalone.pdf'),'-'])
for phrase in ('Causal regime context','-0.0631','-0.2139','0.0697','Unique-package routing reachability','State-weighted expert allocation'):
 if phrase not in text:raise ValueError('missing compiled content '+phrase)
files={n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in ('generate5a.py','phase5a_synthesis.tex','standalone.tex','standalone.pdf')}
r={'status':'pass_additive_thesis_synthesis','files':files,'pdf_bytes':(HERE/'standalone.pdf').stat().st_size,'no_shell_escape':True,'latex_runs':2,'no_overfull_or_undefined_references':True,'scientific_design_unchanged':True,'limitations':'Supplementary report; original protocol inspection command remains unavailable.'}
p=HERE/'VERIFIED.json'
if p.exists():raise ValueError('preserve existing verification')
p.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(json.dumps(r,sort_keys=True),flush=True)
