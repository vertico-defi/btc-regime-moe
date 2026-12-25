"""Conservative PDF layout verification, without inspecting private source data.

Checks page count, legible extracted section text and every rasterized page for
ink touching the physical page edge. This complements LaTeX's overfull-box and
reference checks; it is an automated structural inspection, not a human review.
"""
import re,subprocess,tempfile
from pathlib import Path
import numpy as np
from PIL import Image

def check(path):
 path=Path(path).resolve(strict=True)
 info=subprocess.run(['pdfinfo',str(path)],capture_output=True,text=True,timeout=60)
 if info.returncode:raise ValueError('PDF metadata inspection failed')
 m=re.search(r'^Pages:\s*(\d+)\s*$',info.stdout,re.MULTILINE)
 if not m or not 1<=int(m.group(1))<=200:raise ValueError('invalid PDF page count')
 pages=int(m.group(1));text=subprocess.run(['pdftotext','-layout',str(path),'-'],capture_output=True,text=True,timeout=120)
 if text.returncode or 'Crossed upstream and gate seeds' not in text.stdout:raise ValueError('PDF text extraction/section inspection failed')
 with tempfile.TemporaryDirectory(prefix='phase4b-pdf-layout-') as td:
  prefix=Path(td)/'page';p=subprocess.run(['pdftoppm','-r','60','-gray','-png',str(path),str(prefix)],capture_output=True,text=True,timeout=300)
  if p.returncode:raise ValueError('PDF rasterization failed '+p.stderr[-500:])
  images=sorted(Path(td).glob('page-*.png'))
  if len(images)!=pages:raise ValueError('PDF raster page count mismatch')
  for i,q in enumerate(images,1):
   with Image.open(q) as im:arr=np.asarray(im.convert('L'))
   if arr.ndim!=2 or min(arr.shape)<100:raise ValueError('invalid PDF page raster')
   ink=arr<220;border=6
   if ink[:border,:].any() or ink[-border:,:].any() or ink[:,:border].any() or ink[:,-border:].any():raise ValueError('PDF ink touches page edge on page '+str(i))
 return {'status':'pass','pages':pages,'raster_dpi':60,'edge_clearance_pixels':6,'scope':'text extraction and rasterized physical page edges; LaTeX log separately checked for overfull boxes/references'}
