"""Read-only candidate production terminal; does not launch a service."""
import argparse,json,sys,time
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
import production_views as five_views
def show(folder,synthetic=False):
 state=five_views.snapshot(folder);utc=datetime.fromtimestamp(state['timestamp_ms']/1000,timezone.utc).isoformat();age=None if state['exchange_ms'] is None else time.time_ns()//1000000-state['exchange_ms'];decision=state.get('decision') or {};pred=decision.get('predictions',{})
 print('SYNTHETIC FIXTURE ONLY' if synthetic else 'PRODUCTION PAPER ONLY',' UTC',utc,'quote age ms',age,'missed',state['missed'],'faulted',state['faulted'])
 print('Policy State Action Equity USDT Gross return Max drawdown Turnover Alerts')
 for row in state['accounts']:
  key=row['policy'];p=pred.get(key,{});fmt=lambda x: '--' if x is None else f'{x:.2f}';pct=lambda x:'--' if x is None else f'{100*x:+.2f}%'
  print(f"{key:5} {row['position']:>5} {str(p.get('reason','--')):8} {fmt(row['equity']):>11} {pct(row['gross_return']):>12} {100*row['max_drawdown']:>11.2f}% {row['turnover']:>8} {row['pending'] or ('HALTED' if row['halted'] else '--')}")
 if not state['accounts']:print('Five accounts are not enrolled; warming up or waiting for the first on-time decision.')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--folder',required=True);p.add_argument('--synthetic-root');p.add_argument('command',choices=('view','trace','report'));p.add_argument('--policy',choices=five_views.ROSTER);p.add_argument('--follow',action='store_true');a=p.parse_args()
 if a.synthetic_root:
  base=ROOT/'tmp/synthetic';fixture=Path(a.synthetic_root).absolute()
  if base.is_symlink() or base.resolve()!=base or fixture.parent!=base or fixture.is_symlink() or fixture.resolve()!=fixture:raise ValueError('unsafe synthetic fixture root')
  five_views.ROOT=fixture
 if a.command=='view':
  while True:
   show(a.folder,synthetic=bool(a.synthetic_root))
   if not a.follow:break
   time.sleep(2)
 elif a.command=='trace':
  if a.policy is None:raise ValueError('trace requires --policy')
  result=five_views.inspect(a.folder,a.policy)
  if a.synthetic_root:result['scope']='SYNTHETIC FIXTURE ONLY'
  print(json.dumps(result,indent=2,allow_nan=False))
 else:
  result=five_views.report(a.folder)
  if a.synthetic_root:result['scope']='SYNTHETIC FIXTURE ONLY'
  print(json.dumps(result,indent=2,allow_nan=False))
if __name__=='__main__':
 try:main()
 except (OSError,ValueError,KeyError) as exc:raise SystemExit('FIVE_VIEW_UNAVAILABLE: '+str(exc))
