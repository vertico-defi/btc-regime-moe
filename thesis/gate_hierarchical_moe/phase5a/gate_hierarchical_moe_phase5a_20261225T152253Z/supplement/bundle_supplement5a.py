"""Create and independently verify a provenance-linked supplementary review ZIP.

The original review ZIP and all existing completion receipts stay unchanged.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'phase5a_runner/src'
sys.path.insert(0, str(SRC))
import archive5a
import hmmfit5a
from worker5a import Context

NAME = 'phase5a_regime_gate_review_small.zip'


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def assemble(source, additions):
    archive5a.verify_zip(source)
    with zipfile.ZipFile(source) as z:
        payload = {name: z.read(name) for name in z.namelist() if name != 'MANIFEST.json'}
    for name, path in additions.items():
        if name in payload or path.is_symlink() or not path.is_file(): raise ValueError('unsafe supplemental member')
        payload[name] = path.read_bytes()
    payload['supplement/README.txt'] = (
        'This review supplements the original archive without changing its scientific artifacts.\n'
        'Run offline_verify5a.py and offline_aggregate5a.py in a network-isolated environment.\n'
        'The supplemental file contains aggregated category counts, not prices, timestamps or individual trades.\n'
        'Private observations, model weights, orders and ledgers remain unavailable to offline reviewers.\n'
    ).encode()
    manifest = [{'path': n, 'bytes': len(v), 'sha256': sha_bytes(v)} for n, v in sorted(payload.items())]
    payload['MANIFEST.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()
    return payload


def main():
    ctx = Context()
    if not ctx.guard(): raise RuntimeError('resource guard missing')
    source = ROOT / NAME
    science = ROOT / 'SCIENCE_COMPLETE.json'
    archive_receipt = json.loads((ROOT / 'ARCHIVE_VERIFIED.json').read_text())
    supplement_receipt = json.loads((ROOT / 'supplement/SUFFICIENT_VERIFIED.json').read_text())
    sufficient = ROOT / 'supplement/sufficient_counts.json'
    if (archive_receipt.get('status') != 'pass' or archive_receipt.get('sha256') != hmmfit5a.sha(source)
            or archive_receipt.get('science_sha256') != hmmfit5a.sha(science)
            or supplement_receipt.get('status') != 'pass_independent_contingency_reduction'
            or supplement_receipt.get('sufficient_sha256') != hmmfit5a.sha(sufficient)):
        raise ValueError('verified original science, archive, or supplement is missing')
    additions = {
        'offline_aggregate5a.py': ROOT / 'supplement/offline_aggregate5a.py',
        'sufficient_counts.json': sufficient,
        'supplement/build_sufficient5a.py': ROOT / 'supplement/build_sufficient5a.py',
        'supplement/test_sufficient5a.py': ROOT / 'supplement/test_sufficient5a.py',
        'supplement/test_fixture5a.py': ROOT / 'supplement/test_fixture5a.py',
        'supplement/test_archive5a.py': ROOT / 'supplement/test_archive5a.py',
        'supplement/SUPPLEMENT_FROZEN.json': ROOT / 'supplement/SUPPLEMENT_FROZEN.json',
        'supplement/SUFFICIENT_VERIFIED.json': ROOT / 'supplement/SUFFICIENT_VERIFIED.json',
        'supplement/protocol_erratum.json': ROOT / 'receipts/protocol_erratum.json',
    }
    payload = assemble(source, additions)
    target = ROOT / 'supplement' / NAME
    temp = ROOT / 'supplement' / (NAME + '.tmp')
    if target.is_symlink() or temp.exists() or temp.is_symlink(): raise ValueError('unsafe supplemental archive target')
    if target.exists():
        archive5a.verify_zip(target)
        with zipfile.ZipFile(target) as z:
            if set(z.namelist()) != set(payload) or any(z.read(n) != b for n, b in payload.items()):
                raise ValueError('existing supplemental archive differs')
    else:
        with temp.open('xb') as f:
            with zipfile.ZipFile(f, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
                for name, data in sorted(payload.items()): z.writestr(name, data)
            f.flush(); os.fsync(f.fileno())
        archive5a.verify_zip(temp)
        os.replace(temp, target)
    count = archive5a.verify_zip(target)
    bwrap = shutil.which('bwrap')
    if not bwrap: raise RuntimeError('bubblewrap unavailable')
    venv = ROOT.parent / 'macrohft_benchmark/.venv311'
    results = {}
    with tempfile.TemporaryDirectory(prefix='phase5a-supplement-offline-', dir=ROOT / 'tmp') as td:
        td = Path(td)
        with zipfile.ZipFile(target) as z: z.extractall(td)
        for n in ('_venv', '_home', '_tmp'): (td / n).mkdir()
        parent_net = os.readlink('/proc/self/ns/net')
        common = [bwrap, '--ro-bind', '/', '/', '--bind', str(td), '/tmp', '--ro-bind', str(venv), '/tmp/_venv',
                  '--tmpfs', str(ROOT.parent.parent), '--unshare-net', '--chdir', '/tmp', '--setenv', 'HOME', '/tmp/_home',
                  '--setenv', 'TMPDIR', '/tmp/_tmp', '--setenv', 'MPLCONFIGDIR', '/tmp/_tmp/mpl',
                  '--setenv', 'OPENBLAS_NUM_THREADS', '1', '--setenv', 'OMP_NUM_THREADS', '1',
                  '--setenv', 'PHASE5A_PARENT_NETNS', parent_net, '--', '/tmp/_venv/bin/python', '-I', '-B']
        for filename in ('offline_verify5a.py', 'offline_aggregate5a.py'):
            if not ctx.guard(): raise RuntimeError('resource guard missing')
            p = subprocess.run([*common, '/tmp/' + filename], capture_output=True, text=True, timeout=1800)
            if p.returncode: raise RuntimeError(filename + ' failed: ' + p.stderr[-4000:])
            results[filename] = json.loads(p.stdout.strip().splitlines()[-1])
        if results['offline_verify5a.py'].get('status') != 'pass' or results['offline_verify5a.py'].get('network_isolated') is not True:
            raise ValueError('original offline checks failed')
        if results['offline_aggregate5a.py'].get('status') != 'pass_independent_contingency_reduction':
            raise ValueError('supplemental offline checks failed')
    receipt = {'status': 'pass', 'path': str(target), 'bytes': target.stat().st_size,
               'sha256': hmmfit5a.sha(target), 'members': count, 'crc': True, 'exact_manifest': True,
               'network_isolated': True, 'under_10_MiB': target.stat().st_size < 10 * 1024 * 1024,
               'original_archive_sha256': archive_receipt['sha256'], 'science_sha256': hmmfit5a.sha(science),
               'sufficient_sha256': hmmfit5a.sha(sufficient), 'independent': results}
    hmmfit5a._write_once(ROOT / 'supplement/ARCHIVE_VERIFIED.json', (json.dumps(receipt, sort_keys=True) + '\n').encode())
    print(json.dumps(receipt, sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
