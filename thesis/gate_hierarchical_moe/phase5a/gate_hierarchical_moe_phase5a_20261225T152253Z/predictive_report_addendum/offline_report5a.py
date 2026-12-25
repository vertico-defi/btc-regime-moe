"""Rebuild the predictive-score report from the compact archive offline."""
import json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def main():
 parent=os.environ.get('PHASE5A_PARENT_NETNS')
 if not parent or os.readlink('/proc/self/ns/net')==parent:raise ValueError('network isolation not established')
 d=ROOT/'score_addendum';names=('PREDICTIVE_REPORT.md','predictive_addendum.tex','predictive_standalone.tex')
 expected={n:(d/n).read_bytes() for n in names};pdf=d/'predictive_standalone.pdf'
 old=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],text=True,timeout=60)
 p=subprocess.run([sys.executable,'-I','-B',str(d/'report5a.py')],capture_output=True,text=True,timeout=180)
 if p.returncode:raise RuntimeError('predictive report rebuild failed: '+p.stderr[-2000:])
 if any((d/n).read_bytes()!=expected[n] for n in names):raise ValueError('predictive report source differs')
 new=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],text=True,timeout=60)
 if old!=new or 'Supplementary predictive scores' not in new:raise ValueError('predictive PDF text differs')
 print(json.dumps({'status':'pass_offline_predictive_report','network_isolated':True,'latex_rebuilt':True},sort_keys=True))
if __name__=='__main__':main()
