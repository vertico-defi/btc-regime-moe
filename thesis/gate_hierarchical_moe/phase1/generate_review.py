"""Consolidate all Phase 1 JSON outputs; refuse incomplete experiment."""
from pathlib import Path
import json,sys,subprocess
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from report_results import produce,package,training_curves
P=Path(__file__).resolve().parent

def main():
 out=P/'review';out.mkdir(exist_ok=True);rows=[];daily=[];expected=[]
 for fold in (1,2,3):
  for seed in (42,43,44):
   for mode in ('raw','calibrated'):
    for arm in range(1,8):expected.append((fold,seed,mode,arm,P/f'runs/phase1/fold{fold}_seed{seed}/{mode}_arm{arm}.json'))
 missing=[str(p) for _,_,_,_,p in expected if not p.exists()]
 if missing:raise RuntimeError('missing required replay outputs: '+', '.join(missing))
 for fold,seed,mode,arm,p in expected:
  r=json.loads(p.read_text());assert (r['fold'],r['seed'],r['mode'],r['arm'])==(fold,seed,mode,arm)
  if not r['complete']:raise RuntimeError('unresolved replay: '+str(p))
  rows.append({'fold':fold,'seed':seed,'replay':mode,'arm':arm,'gross_return':r['gross_compounded'],'sharpe':r['sharpe'],'max_drawdown':r['maximum_drawdown'],'turnover':r['turnover'],'occupancy_long':r['occupancy_slots'].get('1',0),'occupancy_flat':r['occupancy_slots'].get('0',0),'occupancy_short':r['occupancy_slots'].get('-1',0)})
  marks={int(k):v for k,v in r['utc_boundary_equity'].items()};valid={int(k):v for k,v in r['utc_boundary_valid'].items()}
  for day in sorted(marks):
   if day+1 in marks:
    value=(marks[day+1]/marks[day]-1) if valid[day] and valid[day+1] else None
    daily.append({'fold':fold,'seed':seed,'replay':mode,'arm':arm,'date':str(pd.Timestamp(day,unit='D',tz='UTC').date()),'daily_return':value})
 metrics=pd.DataFrame(rows);days=pd.DataFrame(daily);metrics.to_csv(out/'metrics.csv',index=False);days.to_csv(out/'daily_returns.csv',index=False);produce(out/'daily_returns.csv',out/'metrics.csv',out)
 for name,col in [('turnover','turnover'),('drawdown','max_drawdown')]:
  fig,ax=plt.subplots(figsize=(8,4));metrics.groupby(['replay','arm'])[col].mean().unstack(0).plot.bar(ax=ax);ax.set_title(name+' by arm (fold/seed mean)');fig.tight_layout();fig.savefig(out/(name+'.pdf'));fig.savefig(out/(name+'.png'),dpi=160);plt.close(fig)
 fig,ax=plt.subplots(figsize=(8,4));m=metrics.groupby('arm')[['occupancy_long','occupancy_flat','occupancy_short']].sum();m.div(m.sum(1),axis=0).plot.bar(stacked=True,ax=ax);ax.set_title('Position occupancy');fig.tight_layout();fig.savefig(out/'occupancy.pdf');fig.savefig(out/'occupancy.png',dpi=160);plt.close(fig)
 fig,ax=plt.subplots(figsize=(9,5))
 for (fold,seed,mode,arm),g in days.groupby(['fold','seed','replay','arm']):
  if arm!=6 or mode!='calibrated' or g.daily_return.isna().any():continue
  q=g.sort_values('date');ax.plot(pd.to_datetime(q.date),np.cumprod(1+q.daily_return.values),label=f'fold {fold} seed {seed}')
 ax.set_title('Nonlinear calibrated equity by fold and seed');ax.legend(ncol=2,fontsize=6);fig.tight_layout();fig.savefig(out/'equity.pdf');fig.savefig(out/'equity.png',dpi=160);plt.close(fig)
 log=P/'logs/phase1.log'
 if log.exists():training_curves(log,out)
 (out/'EXPERIMENT_REVIEW.md').write_text('# Retrospective Phase 1 review\n\nDevelopment dates were previously examined. Midpoint fills and synthetic shorts are idealized; results do not establish executable profitability. See metrics and paired bootstrap tables for estimates, undefined cases and limitations. This automated review does not yet include reliability plots, complete per-class metrics, trade-level attribution, formal independent replay audit or the full thesis interpretation requested by the protocol; missing analyses must not be interpreted as negative results.\n')
 (out/'methodology_and_results.tex').write_text('\\documentclass{article}\n\\usepackage{booktabs}\\usepackage{graphicx}\n\\begin{document}\n\\section*{Retrospective Gate BTC/USDT experiment}\nMidpoint fills, synthetic shorts and zero transaction costs are idealized. All evaluation periods are retrospective.\\par\n\\input{metrics.tex}\n\\input{paired_bootstrap.tex}\n\\end{document}\n')
 try:subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','methodology_and_results.tex'],cwd=out,check=True,stdout=subprocess.DEVNULL)
 except (FileNotFoundError,subprocess.CalledProcessError) as ex:(out/'latex_error.txt').write_text(str(ex))
 files=[p for p in out.rglob('*') if p.is_file() and p.name!='archive_integrity.json']+[P/'SOURCE_PROTOCOL.md',P/'PROVENANCE.md',P/'split_manifest.json']+list(P.glob('*.py'))+list(P.glob('*.cpp'))+list(P.glob('*.sh'))
 for folder,patterns in [('runs/phase1',('*.pt','*.npz','*.json')),('data',('*manifest*','*audit*')),('logs',('*.log',))]:
  base=P/folder
  for pattern in patterns:files.extend(base.rglob(pattern))
 files=sorted(set(p for p in files if p.is_file()))
 result=package(P,files,P/'gate_hierarchical_moe_phase1_review.zip');(out/'archive_integrity.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=='__main__':main()
