"""Render report PDF pages and detect visible edge clipping and missing text."""
import hashlib,json,os,subprocess,tempfile
from pathlib import Path
import scope6a
import numpy as np
from PIL import Image
import production6a,store6a
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design,config=production6a.configuration();manifest=ROOT/'review/REPORT_MANIFEST.json';report=json.loads(manifest.read_text())
 if report.get('status')!=scope6a.status('pass_report') or report.get('design_sha256')!=design:raise ValueError('report prerequisite')
 for name,want in report['sha256'].items():
  if sha(ROOT/name)!=want:raise ValueError('report file changed '+name)
 receipt=ROOT/'receipts/REPORT_VISUAL_CHECK.json'
 if receipt.exists():
  v=json.loads(receipt.read_text())
  if v.get('status')!=scope6a.status('pass_rendered_figure_and_page_checks') or v.get('report_manifest_sha256')!=sha(manifest):raise ValueError('stale visual evidence')
  return v
 targets=['review/thesis/phase6a.pdf']+[f'review/figures/{x}.pdf' for x in ('gains_fallback','calibration','wealth','paired_intervals','calls_fills')];results=[]
 with tempfile.TemporaryDirectory(prefix='phase6a-render-',dir=ROOT/'tmp') as tmp:
  tmp=Path(tmp)
  for n,path in enumerate(targets):
   if guard() is not True:raise RuntimeError('lost resource guard')
   prefix=tmp/f'page_{n}';p=subprocess.run(['pdftoppm','-r','72','-png',str(ROOT/path),str(prefix)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
   pages=sorted(tmp.glob(prefix.name+'-*.png'))
   if p.returncode or not pages:raise ValueError('PDF rendering failed '+path)
   for page in pages:
    with Image.open(page) as im:arr=np.asarray(im.convert('RGB'))
    if arr.ndim!=3 or min(arr.shape[:2])<100:raise ValueError('invalid rendered page')
    ink=np.any(arr<245,axis=2)
    if np.count_nonzero(ink)<100 or np.any(ink[:2]) or np.any(ink[-2:]) or np.any(ink[:,:2]) or np.any(ink[:,-2:]):raise ValueError('blank or clipped rendered page '+path)
   text=subprocess.run(['pdftotext',str(ROOT/path),'-'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
   if text.returncode or len(text.stdout.strip())<10:raise ValueError('missing extractable PDF text '+path)
   results.append({'path':path,'pdf_sha256':sha(ROOT/path),'pages':len(pages),'nonblank_and_edge_margins':'pass','extractable_text_bytes':len(text.stdout)})
 out={'status':scope6a.status('pass_rendered_figure_and_page_checks'),'design_sha256':design,'report_manifest_sha256':sha(manifest),'rendered':results,'scope':'automated raster edge-margin and text checks; overfull LaTeX is independently rejected during build'};store6a.put_once(receipt,store6a.encode(out));return out
