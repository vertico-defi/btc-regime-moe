"""Pin the source experiment. The compact audit never asserts price-grid verification."""
from pathlib import Path
from zipfile import ZipFile
import hashlib, gzip, io, json
import numpy as np
import pandas as pd
import scipy
import platform
from engine import (BASE,END,ARMS,OLD,CELLS,BOUNDS,sha,put,get,original,linked,clean)
import paired
from inputs_f import check_inputs,D_NAME

E_NAME='gate_hierarchical_moe_phase1e_20261219T191902Z'
E_SHA='5823dfe117d9104404107bef63a4d8fc87638bcab838ac1f27700e2919a106df'
A_SHA='f332fe6bb95e30f32314eaf6e15e6790a3883d88ef8574e8710ac0c361b062bf'
P_SHA='aeda967d194eee1dbeda90b7c4b777a839f942f92304bb2f104dcd3bb804f322'
F_SHA='59e70e41004fe2655879c72da5fed9b401a1789befba269652c39a5c4ae2fcc1'
CODE=Path(__file__).resolve().parent
MONTHS=list(pd.period_range('2022-06','2025-12',freq='M').astype(str))
def digest(b):
    return hashlib.sha256(b).hexdigest()

def close(x,y):
    np.testing.assert_allclose(np.asarray(x,float),np.asarray(y,float),atol=2e-10,rtol=0,equal_nan=True)

def compact(path,out,E=None):
    assert __debug__ and sha(CODE/'PROTOCOL.md')==F_SHA
    assert sha(path)==E_SHA,'Use the original Phase 1E compact ZIP'
    out.mkdir(parents=True,exist_ok=True)
    with ZipFile(path) as z:
        records=json.loads(z.read('MANIFEST.json'))
        assert z.testzip() is None and len(z.namelist())==55 and len(records)==54
        assert {i['path'] for i in records}==set(z.namelist())-{'MANIFEST.json'}
        for row in records:
            data=z.read(row['path'])
            assert len(data)==row['bytes'] and digest(data)==row['sha256']
        cfg=json.loads(z.read('CONFIG_FROZEN.json'))
        assert cfg['run_id']==E_NAME and digest(z.read('PROTOCOL.md'))==P_SHA
        assert cfg['seeds']==[42,43,44] and cfg['arms']==['P0','P1','P2','Q','QD']
        files=[Path(n).name for n,h in cfg['source_hashes'].items() if '/'+E_NAME+'/' in n]
        assert len(files)==15
        for n,h in cfg['source_hashes'].items():
            if '/'+E_NAME+'/' in n:
                assert digest(z.read(Path(n).name))==h
        for f,bounds in BOUNDS.items():
            dates=cfg['phase1_split_manifest']['folds'][f-1]['E']
            assert tuple(int(pd.Timestamp(t).timestamp()*1000) for t in dates)==bounds
        log=z.read('run.log').decode()
        assert 'ALL_PATHS_COMPLETE' in log and 'REPORT_COMPLETE' in log
        assert sorted({l.split()[-1] for l in log.splitlines() if l.startswith('GRID_HASH ')})==MONTHS
        if E:
            for n in files+['CONFIG_FROZEN.json','AMENDMENTS.md','data/preparation_checks.json']+[
                      f'data/fold{f}_calibration.json' for f in BOUNDS]:
                assert sha(E/n)==digest(z.read(n)),n
            assert (E/'run.log').read_bytes().startswith(z.read('run.log'))
            assert (E/'test.log').read_bytes().startswith(z.read('test.log'))
            assert b'OK' in z.read('test.log')
        def table(n):
            data=z.read('review/'+n)
            t=pd.read_csv(io.BytesIO(gzip.decompress(data) if n.endswith('.gz') else data),float_precision='round_trip')
            if 'arm' in t:
                t=t[t.arm.isin(ARMS)].copy()
            if 'mode' in t:
                t['cell']=t['mode'].map({'raw':'00','calibrated':'11'})
            return t
        d=table('daily_returns.csv.gz')
        a=table('annual_metrics.csv')
        g=table('entry_groups.csv')
        l=table('linked_metrics.csv')
        bc=table('paired_contrasts.csv')
        assert len(d)==19728 and len(a)==54 and len(g)==270 and len(l)==18
        keys=['fold','seed','arm','cell']
        assert not a.duplicated(keys).any() and not g.duplicated(keys+['group']).any()
        days=d.set_index(keys).sort_index()
        groups=g.groupby(keys).sum(numeric_only=True)
        for key,row in a.set_index(keys).iterrows():
            v=days.loc[key].sort_values('day')
            r=v['return'].to_numpy()
            line=groups.loc[key]
            assert len(r)==(366 if key[0]==2 else 365)
            close([np.prod(1+r)-1,np.sqrt(365)*r.mean()/r.std(ddof=1)],
                  [row.gross_return,row.sharpe])
            assert line.fills==row.trades and line.fills*2==row.turnover
            for suffix in ['account_pnl_sum','additive_trade_log_return']:
                total=sum(line[x+'_'+suffix] for x in ('hit','timeout','gap'))
                close(total if suffix=='account_pnl_sum' else np.expm1(total),row.gross_return)
        link=linked(a,d)
        for tab in (l,link):
            tab.sort_values(['seed','cell','arm'],inplace=True)
        for col in ['gross_return','sharpe','max_drawdown_fine','max_drawdown_daily','turnover']:
            close(l[col],link[col])
        pair=paired.compute(d,out,partial=True)
        for r in pair.itertuples():
            if r.effect in ('S00','S11'):
                orig=bc[(bc.contrast==r.contrast)&(bc.cell==r.effect[1:])&(bc.block_days==r.block_days)]
                assert len(orig)==1
                close(orig.iloc[0][['estimate','lower','upper']],[r.estimate,r.lower,r.upper])
        link.to_csv(out/'linked_existing.csv',index=False)
        a.drop(columns='mode').to_csv(out/'annual_existing.csv',index=False)
        put(out/'compact_checks.json',dict(archive=E_SHA,manifest_members=54,recorded_grid_months=43,
             archived_annual_summaries_reconciled=54,archived_daily_rows=len(d),paired_old_intervals=18,
             scope='Aggregate arithmetic only. No raw-data or per-trade validation claimed by this stage.'),2)
        return cfg,days,g.set_index(keys+['group']).sort_index(),a.set_index(keys).sort_index()

def grid_verify(A,E,out):
    manifest=A/'data/midpoint_hashes.json'
    am=A/'RUN_MANIFEST.json'
    assert sha(am)==A_SHA
    original_files=get(am)['files']
    for p in (manifest,A/'decimal_midpoint.py'):
        relative=p.relative_to(A).as_posix()
        candidate=[v for k,v in original_files.items() if k==relative or k.endswith('/'+A.name+'/'+relative)]
        assert candidate==[sha(p)],p
    meta=get(manifest)
    grid=A.parents[1]/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat'
    assert grid.resolve()==Path(meta['source']).resolve() or not Path(meta['source']).exists()
    rows=[]
    with grid.open('rb',buffering=0) as src:
        for period in MONTHS:
            lo=int(pd.Timestamp(period+'-01',tz='UTC').timestamp()*1000)
            hi=int((pd.Timestamp(period+'-01',tz='UTC')+pd.offsets.MonthBegin()).timestamp()*1000)
            assert BASE<=lo<hi<=END
            size=((hi-lo)//100)*8
            item=meta['months'][period]
            assert size==item['bytes']
            src.seek((lo-BASE)//100*8)
            h=hashlib.sha256()
            left=size
            while left:
                chunk=src.read(min(4194304,left))
                if not chunk: raise EOFError(period)
                h.update(chunk)
                left-=len(chunk)
            assert item['sha256']==h.hexdigest(),period
            rows.append(dict(month=period,bytes=size,sha256=h.hexdigest()))
            print('GRID_BYTES_VERIFIED',period,flush=True)
    old=E/'data/grid_verification.json'
    if old.exists():
        rec=get(old)
        assert rec['status']=='pass' and sorted(rec['monthly_slices'],key=lambda r:r['month'])==rows
    put(out/'grid_verification.json',dict(status='pass',monthly_slices=rows,
        no_2026_bytes_read=True,historical_record_present=old.exists()),2)
    return grid

def freeze(work,E,A,archive,out,cfg):
    assert get(A/'split_manifest.json')==cfg['phase1_split_manifest']
    root=A.parents[1]
    sources={}
    def record(p):
        key=p.relative_to(root).as_posix() if p.is_relative_to(root) else p.name
        sources[key]=sha(p)
    for n,h in cfg['source_hashes'].items():
        if '/'+E_NAME+'/' in n: record(E/Path(n).name)
        if n.endswith(('transforms.json','predictions_e.npz')):
            p=A/n.split('/'+A.name+'/')[-1]
            record(p)
            assert sha(p)==h
    for p in [archive,E/'CONFIG_FROZEN.json',E/'data/preparation_checks.json',E/'AMENDMENTS.md',
              A/'RUN_MANIFEST.json',A/'split_manifest.json',A/'data/midpoint_hashes.json',A/'decimal_midpoint.py',
              A.parent/D_NAME/'phase1d_diagnostic_review.zip']:
        record(p)
    launch=E/'run_phase1e.sh'
    if launch.exists():
        assert 'production.py' in launch.read_text()
        record(launch)
    checks=[]
    for f in BOUNDS:
        record(E/f'data/fold{f}_calibration.json')
        record(E/f'data/fold{f}_direction.npz')
        for s in paired.SEEDS:
            record(E/f'data/fold{f}_seed{s}_breakout.npz')
            check=check_inputs(E,A,f,s)
            checks.append(check)
            for c in OLD:
                for a in ARMS:
                    path=original(E,f,s,c,a)
                    for n in ['COMPLETE.json','decision_trace.npz']: record(path/n)
            print('INPUTS_CHECKED',f,s,flush=True)
    input_summary=dict(sources=sources,checks=checks,grid_verification_sha=sha(out/'grid_verification.json'),
                       launcher_present=launch.exists(),log_prefix_verified=True)
    put(out/'provenance.json',input_summary,2)
    spec=dict(experiment='1F',parent=E.name,protocol_sha=F_SHA,provenance_sha=sha(out/'provenance.json'),
         seeds=paired.SEEDS,UTC_exclusive_ms=BOUNDS,cell_order=CELLS,arms=ARMS,
         expected_keys=[[f,s,c,a] for f in BOUNDS for s in paired.SEEDS for c in CELLS for a in ARMS],
         convention='cell digits are breakout then direction, 0 raw and 1 calibrated',
         execution='1E chronology. 100ms entry/exit. One fixed 1x position. No reversal. First recovery. Annual reset.',
         calendar_guard_ms=600200,barrier=.005,horizon_ms=600000,fees=0,direction_cuts=[.45,.55],
         cutoff_source='provenance.json: training hit prevalence from each transform',
         plan='PROTOCOL.md sections 5-6. Zero interest, sample SD, sqrt(365), per-seed linked differences, then mean.',
         bootstrap=dict(widths=[7,3,14],seed=20261219,count=5000,batch=100),fitting=False,
         tolerances='Exact clocks/orders. Ledger and mark absolute/relative 2e-10. Direction 2e-13, breakout 2 stored eps. See checks.',
         environment=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,scipy=scipy.__version__,platform=platform.system()),
         code={p.name:sha(p) for p in sorted(CODE.iterdir()) if p.is_file() and p.suffix in ('.md','.py','.sh')})
    frozen=work/'CONFIG_FROZEN.json'
    if frozen.exists():
        assert get(frozen)==clean(spec),'Incompatible resume. Do not mix outputs from changed inputs or code.'
    else:
        put(frozen,spec,2)
    return sha(frozen),{(r['fold'],r['seed']):r['cutoff'] for r in checks},sources

if __name__=='__main__':
    import sys
    compact(Path(sys.argv[1]),Path(sys.argv[2]))
    print('ARCHIVED_SUMMARIES_RECONCILED_ONLY 54 paths, 19728 daily rows, 18 existing-cell paired intervals')

