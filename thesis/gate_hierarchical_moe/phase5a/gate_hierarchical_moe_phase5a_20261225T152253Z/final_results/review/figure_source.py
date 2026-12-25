"""Recreate public aggregate matrix and interval figures from JSON tables."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

def main():
 root=Path(__file__).resolve().parent;tables=root/'tables';out=root/'figures';out.mkdir(exist_ok=True)
 matrices=json.loads((tables/'matrices.json').read_text());intervals=json.loads((tables/'intervals.json').read_text());by={(r['contrast'],r['block_days']):r for r in intervals}
 for name in ('DH','D0','GN','GA','I'):
  a=np.asarray(matrices[name],float);bound=max(float(np.nanmax(abs(a))),1e-12);plt.figure(figsize=(4.5,4));plt.imshow(a,cmap='coolwarm',vmin=-bound,vmax=bound);plt.xticks(range(3),(42,43,44));plt.yticks(range(3),(42,43,44));plt.xlabel('Gate seed');plt.ylabel('Upstream seed');plt.colorbar(label='Linked Sharpe difference');plt.tight_layout();plt.savefig(out/(name+'.pdf'));plt.close()
 names=('DH_all','GN_all','GA_all','I_all');plt.figure(figsize=(7,3))
 for i,name in enumerate(names):
  r=by[name,7]
  if all(r[x] is not None for x in ('estimate','lower','upper')):plt.plot([r['lower'],r['upper']],[i,i],'-k');plt.plot(r['estimate'],i,'o')
 plt.axvline(0,color='grey');plt.yticks(range(len(names)),names);plt.tight_layout();plt.savefig(out/'intervals.pdf');plt.close()
if __name__=='__main__':main()
