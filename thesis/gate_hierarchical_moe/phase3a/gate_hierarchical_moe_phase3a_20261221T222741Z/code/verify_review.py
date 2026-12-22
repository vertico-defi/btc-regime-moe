"""Independent arithmetic audit of the portable review; no market or model I/O."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import verify_daily

def check(root):
    out=Path(root)/'review'; daily=pd.read_csv(out/'daily_returns.csv.gz',float_precision='round_trip')
    annual=pd.read_csv(out/'annual_metrics.csv',float_precision='round_trip').set_index(['fold','seed','arm'],verify_integrity=True)
    linked=pd.read_csv(out/'linked_metrics.csv',float_precision='round_trip').set_index(['seed','arm'],verify_integrity=True)
    entry=pd.read_csv(out/'entry_groups.csv',float_precision='round_trip')
    if len(annual)!=90 or len(linked)!=30:raise ValueError('incomplete account keys')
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
    result=verify_daily.check(out/'daily_returns.csv.gz',out/'paired.csv')
    return {'status':'pass','annual_accounts':len(annual),'linked_accounts':len(linked),**result}
if __name__=='__main__': print(check(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parent.parent))
