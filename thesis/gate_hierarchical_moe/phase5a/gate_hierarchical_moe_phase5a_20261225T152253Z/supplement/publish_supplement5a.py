"""Publish the verified aggregate-only review supplement using scoped Git."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'phase5a_runner/src'
sys.path.insert(0, str(SRC))
import hmmfit5a
import publish5a as pub
from worker5a import Context


def main():
    ctx = Context()
    if not ctx.guard(): raise RuntimeError('resource guard missing')
    directory = ROOT / 'supplement'
    arc = json.loads((directory / 'ARCHIVE_VERIFIED.json').read_text())
    stat = json.loads((directory / 'SUFFICIENT_VERIFIED.json').read_text())
    if arc.get('status') != 'pass' or stat.get('status') != 'pass_independent_contingency_reduction':
        raise ValueError('verified supplemental archive or counts missing')
    if hmmfit5a.sha(Path(arc['path'])) != arc['sha256'] or hmmfit5a.sha(directory / 'sufficient_counts.json') != stat['sufficient_sha256']:
        raise ValueError('supplemented artifacts changed')
    sources = {n: directory / n for n in ('build_sufficient5a.py', 'offline_aggregate5a.py',
              'test_sufficient5a.py', 'test_fixture5a.py', 'test_archive5a.py', 'bundle_supplement5a.py',
              'publish_supplement5a.py', 'SUPPLEMENT_FROZEN.json', 'sufficient_counts.json')}
    sources['protocol_erratum.json'] = ROOT / 'receipts/protocol_erratum.json'
    payload = {}
    for name, path in sources.items():
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 5 * 1024 * 1024:
            raise ValueError('unsafe supplemental export ' + name)
        raw = path.read_bytes()
        if name.endswith('.json'):
            pub._assert_aggregate(json.loads(raw))
        payload[name] = pub.safe_text(raw, ROOT)
    summary = {'status': 'pass', 'original_archive_sha256': arc['original_archive_sha256'],
               'supplemental_archive_sha256': arc['sha256'], 'supplemental_archive_bytes': arc['bytes'],
               'network_isolated': arc['network_isolated'], 'counts': stat['counts'],
               'limitations': 'Aggregate joint-category counts permit independent reduction; source records remain private.'}
    pub._assert_aggregate(summary)
    payload['verification.json'] = (json.dumps(summary, sort_keys=True, indent=2) + '\n').encode()
    manifest = {n: {'bytes': len(v), 'sha256': pub.digest(v)} for n, v in sorted(payload.items())}
    payload['EXPORT_MANIFEST.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()
    prefix = pub._dest(ROOT) + 'supplement/'
    names = [prefix + n for n in sorted(payload)]
    snapshot = ROOT / 'publication/snapshots/supplement'
    for name, data in payload.items():
        target = snapshot / name
        hmmfit5a._write_once(target, data)
    allow = ROOT / 'publication/supplement_allowlist.json'
    hmmfit5a._write_once(allow, (json.dumps(names, sort_keys=True) + '\n').encode())
    checkout = pub._checkout_base(ROOT, create=False) / 'checkout'
    def git(*args): return pub.command(checkout, 'git', *args).decode().strip()
    if (git('remote','get-url','origin') != pub.URL or git('remote','get-url','--push','origin') != pub.URL
            or git('branch','--show-current') != 'main'):
        raise ValueError('unexpected publication checkout')
    for name, digest in pub.RULES.items():
        if pub.sha(checkout / name) != digest: raise ValueError('publication workflow changed')
    allowed = set(names)
    if git('diff','--cached','--name-only'): raise ValueError('unrelated staged work')
    for row in git('status','--porcelain','--untracked-files=all').splitlines():
        if row[3:] not in allowed: raise ValueError('unrelated checkout changes')
    remote = git('ls-remote','--heads','origin','refs/heads/main').split()[0]
    head = git('rev-parse','HEAD')
    if head != remote:
        git('fetch','--no-tags','origin','refs/heads/main')
        if git('merge-base',head,remote) == head: git('merge','--ff-only',remote)
        elif git('merge-base',head,remote) != remote or not set(git('diff','--name-only',remote,head).splitlines()) <= allowed:
            raise ValueError('publication checkout diverged')
    receipt = directory / 'GITHUB_VERIFIED.json'
    if receipt.exists():
        saved = json.loads(receipt.read_text()); commit = saved['commit']
        if (saved.get('status') != 'verified' or git('merge-base',commit,remote) != commit
                or set(git('ls-tree','-r','--name-only',commit,'--',prefix).splitlines()) != allowed):
            raise ValueError('supplement publication is not reachable')
        pub.verify_bytes(checkout,commit,payload,prefix)
        print(json.dumps(saved,sort_keys=True),flush=True);return
    for name, data in payload.items():
        p = checkout / (prefix + name)
        if p.is_symlink() or p.resolve() != checkout.resolve() / (prefix + name): raise ValueError('unsafe destination')
        if p.exists() and p.read_bytes() != data: raise ValueError('existing export differs')
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    args = ('python3','thesis/publication/publish.py','--checkout',str(checkout),'--allowlist',str(allow))
    pub.command(checkout,*args,'--dry-run')
    out = json.loads(pub.command(checkout,*args,'--message','Publish Gate MoE Phase 5A independent review supplement').decode())
    commit = out['commit']
    if out['status'] not in ('published','unchanged') or git('ls-remote','--heads','origin','refs/heads/main').split()[0] != commit:
        raise ValueError('remote commit mismatch')
    git('fetch','--no-tags','origin','refs/heads/main')
    if git('rev-parse','FETCH_HEAD') != commit or set(git('ls-tree','-r','--name-only',commit,'--',prefix).splitlines()) != allowed:
        raise ValueError('remote inventory mismatch')
    if out['status'] == 'published' and not set(git('diff','--name-only',commit+'^',commit).splitlines()) <= allowed:
        raise ValueError('publication touched unapproved paths')
    pub.verify_bytes(checkout,commit,payload,prefix)
    result = {'status':'verified','commit':commit,'url':'https://github.com/vertico-defi/btc-regime-moe/commit/'+commit,
              'files':len(payload),'archive_sha256':arc['sha256']}
    hmmfit5a._write_once(receipt,(json.dumps(result,sort_keys=True)+'\n').encode())
    print(json.dumps(result,sort_keys=True),flush=True)


if __name__ == '__main__':
    main()
