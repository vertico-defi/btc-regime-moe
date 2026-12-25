"""Independently rebuild the additive thesis section from the review ZIP."""
import hashlib,json,os,re,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent;HERE=ROOT/'synthesis_v2'
if os.readlink('/proc/self/ns/net')==os.environ.get('PHASE5A_PARENT_NETNS'):raise RuntimeError('network namespace is not isolated')
receipt=json.loads((HERE/'VERIFIED.json').read_text())
if receipt.get('status')!='pass_additive_thesis_synthesis':raise ValueError('synthesis receipt')
for n in ('generate5a.py','phase5a_synthesis.tex','standalone.tex','standalone.pdf'):
 if hashlib.sha256((HERE/n).read_bytes()).hexdigest()!=receipt['files'][n]:raise ValueError('changed synthesis file '+n)
with tempfile.TemporaryDirectory(prefix='synthesis-rebuild-',dir=os.environ['TMPDIR']) as td:
 for _ in range(2):
  p=subprocess.run(['pdflatex','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','-output-directory',td,'standalone.tex'],cwd=HERE,text=True,capture_output=True,timeout=120)
  if p.returncode:raise RuntimeError('LaTeX rebuild failed '+p.stdout[-2000:])
 log=(Path(td)/'standalone.log').read_text(errors='replace')
 if re.search(r'Overfull \\hbox|LaTeX Warning: (?:Reference|Citation).*undefined|There were undefined references',log):raise ValueError('layout or reference issue')
 text=subprocess.check_output(['pdftotext','-layout',str(Path(td)/'standalone.pdf'),'-'],text=True,timeout=30)
 for phrase in ('Causal regime context','-0.0631','-0.2139','0.0697','Unique-package routing reachability'):
  if phrase not in text:raise ValueError('missing compiled content '+phrase)
print(json.dumps({'status':'pass_offline_synthesis','network_isolated':True,'latex_rebuilt':True,'limitation':'Underlying historical observations and account ledgers are not included.'},sort_keys=True))
