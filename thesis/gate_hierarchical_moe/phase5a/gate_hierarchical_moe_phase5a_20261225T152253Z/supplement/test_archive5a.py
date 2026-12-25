"""Synthetic-only archive assembly and isolated independent-reducer test."""
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import archive5a
import bundle_supplement5a
import test_fixture5a


def main():
    fixture, sufficient, _ = test_fixture5a.build()
    with tempfile.TemporaryDirectory(prefix='phase5a-synthetic-supplement-') as name:
        temp=Path(name);(temp/'sufficient_counts.json').write_text(json.dumps(sufficient,sort_keys=True)+'\n')
        additions={'offline_aggregate5a.py':HERE/'offline_aggregate5a.py','sufficient_counts.json':temp/'sufficient_counts.json'}
        payload=bundle_supplement5a.assemble(fixture/'phase5a_regime_gate_review_small.zip',additions)
        archive=temp/'synthetic_supplement.zip'
        with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for n,b in sorted(payload.items()): z.writestr(n,b)
        archive5a.verify_zip(archive)
        extract=temp/'extract';extract.mkdir()
        with zipfile.ZipFile(archive) as z:z.extractall(extract)
        net=os.readlink('/proc/self/ns/net')
        args=['bwrap','--ro-bind','/','/','--bind',str(extract),'/tmp','--tmpfs',str(ROOT.parent.parent),
              '--unshare-net','--chdir','/tmp','--setenv','PHASE5A_PARENT_NETNS',net,'--',
              '/usr/bin/python3','-I','-B','/tmp/offline_aggregate5a.py']
        p=subprocess.run(args,capture_output=True,text=True,timeout=60)
        if p.returncode:raise RuntimeError('synthetic isolated verifier: '+p.stderr)
        result=json.loads(p.stdout)
        if result.get('status')!='pass_independent_contingency_reduction' or result.get('room_comparisons')!=54 or result.get('matching_comparisons')!=108:
            raise ValueError('synthetic offline result mismatch')
        print(json.dumps({'status':'pass_synthetic_isolated_archive_only','crc':True,'exact_manifest':True,
                          'network_isolated':True,'room':54,'matching':108},sort_keys=True))


if __name__=='__main__':main()
