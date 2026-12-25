"""Rebuild the state-weight report from the compact archive offline."""
import json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def main():
 parent=os.environ.get('PHASE5A_PARENT_NETNS')
 if not parent or os.readlink('/proc/self/ns/net')==parent:raise ValueError('network isolation not established')
 d=ROOT/'weight_addendum';names=('STATE_WEIGHT_REPORT.md','state_weight_addendum.tex','state_weight_standalone.tex')
 expected={n:(d/n).read_bytes() for n in names};pdf=d/'state_weight_standalone.pdf'
 old=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],text=True,timeout=60)
 p=subprocess.run([sys.executable,'-I','-B',str(d/'report5a.py')],capture_output=True,text=True,timeout=180)
 if p.returncode:raise RuntimeError('state-weight report rebuild failed: '+p.stderr[-2000:])
 if any((d/n).read_bytes()!=expected[n] for n in names):raise ValueError('state-weight report source differs')
 new=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],text=True,timeout=60)
 if old!=new or 'State-weighted expert allocation' not in new:raise ValueError('state-weight PDF text differs')
 print(json.dumps({'status':'pass_offline_state_weight_report','network_isolated':True,'latex_rebuilt':True},sort_keys=True))
if __name__=='__main__':main()
