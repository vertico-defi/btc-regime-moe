"""Independent arithmetic audit of the portable review; no market or model I/O."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import phase3b_verify_daily as verify_daily

def check(root):
    out=Path(root)/'review'; daily=pd.read_csv(out/'daily_returns.csv.gz',float_precision='round_trip')
    annual=pd.read_csv(out/'annual_metrics.csv',float_precision='round_trip').set_index(['fold','seed','arm'],verify_integrity=True)
    linked=pd.read_csv(out/'linked_metrics.csv',float_precision='round_trip').set_index(['seed','arm'],verify_integrity=True)
    entry=pd.read_csv(out/'entry_groups.csv',float_precision='round_trip')
    if len(annual)!=81 or len(linked)!=27:raise ValueError('incomplete account keys')
    def eq(a,b):
        np.testing.assert_allclose(a,b,rtol=0,atol=2e-9,equal_nan=True)
    def stats(r):
        wealth=np.concatenate(([1.],np.cumprod(1+r))); sd=np.std(r,ddof=1)
        return wealth[-1]-1, np.sqrt(365)*np.mean(r)/sd if sd>0 else np.nan, np.max(1-wealth/np.maximum.accumulate(wealth))
    for (seed,arm), rows in daily.groupby(['seed','arm']):
        rows=rows.sort_values('day'); a=annual.loc[(slice(None),seed,arm),:].sort_index(); l=linked.loc[(seed,arm)]
        for fold in (1,2,3):
            v=rows[rows.fold==fold]; x=a.loc[(fold,seed,arm)]; ret,sharpe,dd=stats(v['return'].to_numpy())
            eq([ret,sharpe,dd],[x.gross_return,x.sharpe,x.max_drawdown_daily]);eq(x.turnover,2*x.trades)
            g=entry[(entry.fold==fold)&(entry.seed==seed)&(entry.arm==arm)&(entry.group==-1)]
            if len(g)!=1:raise ValueError('missing overall exit category')
            g=g.iloc[0];eq(g.fills,x.trades);eq(g.hit_count+g.timeout_count+g.gap_count,x.trades)
            eq(g.hit_log_growth+g.timeout_log_growth+g.gap_log_growth,np.log1p(x.gross_return))
        ret,sharpe,dd=stats(rows['return'].to_numpy());eq([ret,sharpe,dd],[l.gross_return,l.sharpe,l.max_drawdown_daily]);eq(a.turnover.sum(),l.turnover)
        peak=wealth=1.;fine=0.
        for x in a.itertuples():
            fine=max(fine,x.max_drawdown_fine,1-wealth*x.min_equity/peak)
            peak=max(peak,wealth*x.max_equity);wealth*=x.end_equity
        eq(fine,l.max_drawdown_fine);eq(wealth,1+l.gross_return)
    # Independently chain each seed and verify every reported mean daily equity.
    recorded=pd.read_csv(out/'mean_daily_equity.csv',float_precision='round_trip').set_index(['day','arm'],verify_integrity=True)
    if len(recorded)!=1096*9:raise ValueError('incomplete mean daily equity')
    for arm,group in daily.groupby('arm'):
        wealth=[]
        for seed in verify_daily.SEEDS:
            part=group[group.seed==seed].sort_values('day')
            wealth.append(np.cumprod(1+part['return'].to_numpy(dtype=float)))
        days=group[group.seed==verify_daily.SEEDS[0]].sort_values('day')['day'].to_numpy()
        for day,value in zip(days,np.mean(np.stack(wealth),axis=0)):
            eq(recorded.loc[(day,arm),'mean_equity'],value)
    # Rebuild the per-day mean only after compounding each seed separately.
    means_daily=pd.read_csv(out/'mean_daily_equity.csv',float_precision='round_trip').set_index(['day','arm'],verify_integrity=True).sort_index()
    v=daily.sort_values(['arm','seed','day']).copy();v['wealth']=(1+v['return']).groupby([v['arm'],v['seed']]).cumprod()
    calculated=v.groupby(['day','arm'])['wealth'].mean().sort_index()
    if len(means_daily)!=9864 or not means_daily.index.equals(calculated.index):raise ValueError('mean daily equity keys mismatch')
    eq(means_daily['mean_equity'].to_numpy(),calculated.to_numpy())
    # Verify both seed averages and the numbers reproduced in the Markdown table.
    means=pd.read_csv(out/'linked_means.csv',float_precision='round_trip').set_index('arm',verify_integrity=True)
    annmeans=pd.read_csv(out/'annual_means.csv',float_precision='round_trip').set_index(['fold','arm'],verify_integrity=True)
    columns=('gross_return','sharpe','max_drawdown_fine','max_drawdown_daily','turnover')
    report=(out/'REPORT.md').read_text();section=report.split('## Linked financial metrics',1)[1].split('## Paired contrasts',1)[0]
    for arm in verify_daily.ARMS:
        group=linked.xs(arm,level='arm')
        for col in columns:
            avg=np.mean(group[col].to_numpy(dtype=float));eq(means.loc[arm,col],avg)
        expected=[f'{float(means.loc[arm,col]):.5g}' if np.isfinite(means.loc[arm,col]) else 'undefined' for col in columns]
        if '| '+' | '.join([arm,*expected])+' |' not in section:raise ValueError('report linked metrics mismatch '+arm)
        for fold in (1,2,3):
            ag=annual.xs((fold,arm),level=('fold','arm'))
            for col in columns:eq(annmeans.loc[(fold,arm),col],np.mean(ag[col].to_numpy(dtype=float)))
    matches=pd.read_csv(out/'match_summary.csv',float_precision='round_trip')
    if len(matches)!=63:raise ValueError('incomplete matched trade comparisons')
    for x in matches.itertuples():
        left,right=x.contrast.split('-');a=annual.loc[(x.fold,x.seed,left)];b=annual.loc[(x.fold,x.seed,right)]
        eq(x.log_difference,x.left_only_log-x.right_only_log)
        eq(x.log_difference,np.log1p(a.gross_return)-np.log1p(b.gross_return))
        eq(x.common+x.left_only,a.trades);eq(x.common+x.right_only,b.trades)
    result=verify_daily.check(out/'daily_returns.csv.gz',out/'paired.csv')
    return {'status':'pass','annual_accounts':len(annual),'linked_accounts':len(linked),**result}
if __name__=='__main__': print(check(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parent.parent))
