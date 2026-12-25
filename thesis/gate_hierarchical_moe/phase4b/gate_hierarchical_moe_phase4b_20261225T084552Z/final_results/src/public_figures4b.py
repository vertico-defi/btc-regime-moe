"""Rebuild public, aggregate-only Phase 4B figures from published JSON tables."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def run(root):
 root=Path(root);tables=root/'review/tables';out=root/'review/figures';out.mkdir(parents=True,exist_ok=True)
 matrices=json.loads((tables/'matrices.json').read_text()); intervals=json.loads((tables/'intervals.json').read_text())
 arrays={name:np.asarray([[np.nan if v is None else v for v in row] for row in matrices[name]],dtype=float) for name in ('T','N_change','A_change','D1','D2')}
 shared=np.concatenate([np.abs(arrays[name][np.isfinite(arrays[name])]) for name in ('T','N_change','A_change')]);shared_lim=float(shared.max()) if shared.size and shared.max()>0 else 1.
 for name in ('T','N_change','A_change','D1','D2'):
  a=arrays[name];valid=np.abs(a[np.isfinite(a)]);lim=shared_lim if name in ('T','N_change','A_change') else (float(valid.max()) if len(valid) and valid.max()>0 else 1.)
  f,ax=plt.subplots(figsize=(4.8,4));im=ax.imshow(a,cmap='coolwarm',vmin=-lim,vmax=lim);f.colorbar(im,ax=ax,label='Sharpe difference');ax.set(xticks=range(3),yticks=range(3),xticklabels=(42,43,44),yticklabels=(42,43,44),xlabel='Gate seed',ylabel='Upstream seed',title=name.replace('_',' '))
  for i in range(3):
   for j in range(3):ax.text(j,i,'--' if not np.isfinite(a[i,j]) else f'{a[i,j]:.3f}',ha='center',va='center',bbox=dict(facecolor='white',alpha=.7,edgecolor='black' if i==j else 'none'))
  f.tight_layout();f.savefig(out/(name+'.pdf'));plt.close(f)
 rows=[r for r in intervals if r['block_days']==7 and r['contrast'] in ('T_off','T_diag','T_all','N_change_off','A_change_off','D1_off','D2_off')]
 f,ax=plt.subplots(figsize=(7,4))
 for i,r in enumerate(rows):
  if all(r[x] is not None for x in ('estimate','lower','upper')):ax.plot([r['lower'],r['upper']],[i,i],color='black');ax.plot(r['estimate'],i,'o',color='navy')
 ax.axvline(0,color='gray',linewidth=.8);ax.set(yticks=range(len(rows)),yticklabels=[r['contrast'] for r in rows],xlabel='Sharpe contrast (95% interval)',title='Seven-day paired blocks');f.tight_layout();f.savefig(out/'intervals.pdf');plt.close(f)
if __name__=='__main__':
 import sys
 if len(sys.argv)!=2:raise SystemExit('usage: public_figures4b.py PUBLICATION_STAGE_ROOT')
 run(sys.argv[1])
