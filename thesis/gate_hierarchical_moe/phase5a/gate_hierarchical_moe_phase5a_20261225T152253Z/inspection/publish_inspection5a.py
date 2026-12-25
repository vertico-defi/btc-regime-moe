"""Publish the sanitized, read-only inspector addendum through scoped Git."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import hmmfit5a,publish5a as pub

def main():
 verification=json.loads((HERE/'VERIFICATION.json').read_text());archive=json.loads((HERE/'ARCHIVE_VERIFIED.json').read_text())
 if verification.get('status')!='pass_addendum_checks' or archive.get('status')!='pass_addendum_archive' or hmmfit5a.sha(Path(archive['path']))!=archive['sha256']:raise ValueError('verified inspector or archive missing')
 sources={n:HERE/n for n in ('README.md','inspect.sh','inspect_worker5a.py','inspect_guard5a.py','test_inspect5a.py','archive_worker5a.py','archive_guard5a.py','archive.sh','VERIFICATION.json','publish_inspection5a.py')}
 payload={}
 for name,p in sources.items():
  if p.is_symlink() or not p.is_file():raise ValueError('unsafe export')
  if name in verification['source_sha256'] and hmmfit5a.sha(p)!=verification['source_sha256'][name]:raise ValueError('inspector source changed')
  data=pub.safe_text(p.read_bytes(),ROOT)
  if name.endswith('.json'):pub._assert_aggregate(json.loads(data))
  payload[name]=data
 summary={'status':'pass_addendum_archive','archive_sha256':archive['sha256'],'archive_bytes':archive['bytes'],'network_isolated':True,'crc':True,'exact_manifest':True,'original_command_limitation':verification['known_limitation']}
 pub._assert_aggregate(summary);payload['archive_summary.json']=(json.dumps(summary,sort_keys=True,indent=2)+'\n').encode()
 manifest={n:{'bytes':len(v),'sha256':pub.digest(v)} for n,v in sorted(payload.items())};payload['EXPORT_MANIFEST.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
 prefix=pub._dest(ROOT)+'inspection/';names=[prefix+n for n in sorted(payload)];allowed=set(names)
 for n,data in payload.items():hmmfit5a._write_once(ROOT/'publication/snapshots/inspection'/n,data)
 allow=ROOT/'publication/inspection_allowlist.json';hmmfit5a._write_once(allow,(json.dumps(names,sort_keys=True)+'\n').encode())
 checkout=pub._checkout_base(ROOT,create=False)/'checkout'
 def git(*args):return pub.command(checkout,'git',*args).decode().strip()
 if git('remote','get-url','origin')!=pub.URL or git('remote','get-url','--push','origin')!=pub.URL or git('branch','--show-current')!='main':raise ValueError('unexpected Git destination')
 for n,want in pub.RULES.items():
  if pub.sha(checkout/n)!=want:raise ValueError('publication workflow changed')
 if git('diff','--cached','--name-only'):raise ValueError('unrelated staged work')
 for row in git('status','--porcelain','--untracked-files=all').splitlines():
  if row[3:] not in allowed:raise ValueError('unrelated checkout work')
 remote=git('ls-remote','--heads','origin','refs/heads/main').split()[0];head=git('rev-parse','HEAD')
 if head!=remote:
  git('fetch','--no-tags','origin','refs/heads/main')
  if git('merge-base',head,remote)==head:git('merge','--ff-only',remote)
  elif git('merge-base',head,remote)!=remote or not set(git('diff','--name-only',remote,head).splitlines())<=allowed:raise ValueError('diverged checkout')
 receipt=HERE/'GITHUB_VERIFIED.json'
 if receipt.exists():
  old=json.loads(receipt.read_text());commit=old['commit']
  if old.get('status')!='verified' or git('merge-base',commit,remote)!=commit or set(git('ls-tree','-r','--name-only',commit,'--',prefix).splitlines())!=allowed:raise ValueError('existing publication differs')
  pub.verify_bytes(checkout,commit,payload,prefix);print(json.dumps(old,sort_keys=True));return
 for n,data in payload.items():
  p=checkout/(prefix+n)
  if p.is_symlink() or p.resolve()!=checkout.resolve()/(prefix+n):raise ValueError('unsafe destination')
  if p.exists() and p.read_bytes()!=data:raise ValueError('existing export differs')
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
 args=('python3','thesis/publication/publish.py','--checkout',str(checkout),'--allowlist',str(allow));pub.command(checkout,*args,'--dry-run');out=json.loads(pub.command(checkout,*args,'--message','Publish Gate MoE Phase 5A historical inspector addendum').decode());commit=out['commit']
 if out['status'] not in ('published','unchanged') or git('ls-remote','--heads','origin','refs/heads/main').split()[0]!=commit:raise ValueError('remote commit mismatch')
 git('fetch','--no-tags','origin','refs/heads/main')
 if git('rev-parse','FETCH_HEAD')!=commit or set(git('ls-tree','-r','--name-only',commit,'--',prefix).splitlines())!=allowed:raise ValueError('remote inventory mismatch')
 if out['status']=='published' and not set(git('diff','--name-only',commit+'^',commit).splitlines())<=allowed:raise ValueError('unapproved changes')
 pub.verify_bytes(checkout,commit,payload,prefix);result={'status':'verified','commit':commit,'url':'https://github.com/vertico-defi/btc-regime-moe/commit/'+commit,'files':len(payload),'archive_sha256':archive['sha256']}
 hmmfit5a._write_once(receipt,(json.dumps(result,sort_keys=True)+'\n').encode());print(json.dumps(result,sort_keys=True))

if __name__=='__main__':main()
