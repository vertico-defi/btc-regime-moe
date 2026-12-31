"""Verify retained evidence and release bytes without service access or running fixtures."""
from pathlib import Path
import hashlib
import json
import sys

HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    public=json.loads((HERE/'CHECKSUMS.json').read_bytes())
    for name,digest in public.items():
        assert Path(name).name==name and sha(HERE/name)==digest,name
    private=HERE/'private'
    sealed=json.loads((private/'retained-sha256.json').read_bytes())
    for name,digest in sealed.items():
        p=private/name
        assert p.resolve().is_relative_to(private) and sha(p)==digest,name
    read=lambda p:json.loads(p.read_bytes())
    summary=read(HERE/'availability-fixed.json')
    assert summary['minutes']['timely permitted']+summary['minutes']['timely risk veto']==295
    assert sum(summary['minutes'].values())==1440
    assert sum(sum(row.values()) for row in summary['loss_by_trigger'].values())==1145
    results=read(HERE/'fixture-results.json')
    checks=[read(private/('strict-'+name+'.json')) for name in results['strict']]
    assert len({c[0] for c in checks})==1 and all(c[1]['entries']==c[1]['exits']==5 for c in checks)
    assert len(results['bounded'])==12 and results['qualification']=='withheld'
    assert any('heartbeat' in r.get('alerts',[]) and 'production_risk' in r['alerts'] for p in private.glob('test-health-*.jsonl') for r in map(json.loads,p.read_text().splitlines()))
    print('Verified',len(public),'scoped public files and',len(sealed),'private evidence files. Deployment withheld.')
if __name__=='__main__':main()
