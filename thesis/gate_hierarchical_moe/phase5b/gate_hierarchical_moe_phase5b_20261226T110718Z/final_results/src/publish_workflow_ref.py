#!/usr/bin/env python3
"""Publish explicit reviewed text paths from an isolated Git checkout. Never runs experiments."""
import argparse, json, os, re, subprocess, sys
from pathlib import Path
EXPECTED='https://github.com/vertico-defi/btc-regime-moe.git'
SECRET=re.compile(r'ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----')
def git(root,*args,ok=(0,)):
 env={k:v for k,v in os.environ.items() if k not in ('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR')};env.update(GIT_TERMINAL_PROMPT='0',GIT_LITERAL_PATHSPECS='1')
 p=subprocess.run(['git',*args],cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 if p.returncode not in ok:raise RuntimeError('git '+args[0]+' failed: '+p.stderr.strip().replace(str(Path.home()),'<HOME>'))
 return p.stdout.strip()
def remote_ok(fetch,push):
 return fetch.removesuffix('.git')==EXPECTED.removesuffix('.git') and push.removesuffix('.git')==EXPECTED.removesuffix('.git')
def publish(root,paths,message,dry_run=False):
 root=Path(root).resolve()
 if Path(git(root,'rev-parse','--show-toplevel')).resolve()!=root:raise ValueError('not the checkout root')
 if not git(root,'rev-parse','--verify','HEAD'):raise ValueError('missing HEAD')
 if git(root,'diff','--cached','--name-only'):raise ValueError('unrelated staged work exists')
 if not remote_ok(git(root,'remote','get-url','--all','origin'),git(root,'remote','get-url','--push','--all','origin')):raise ValueError('origin does not match approved fetch and push URL')
 branch=git(root,'symbolic-ref','--quiet','--short','HEAD'); head=git(root,'rev-parse','HEAD')
 refs=git(root,'ls-remote','--heads','origin','refs/heads/main').split()
 if len(refs)!=2 or refs[1]!='refs/heads/main':raise ValueError('origin/main unavailable')
 remote_head=refs[0]; retry=head!=remote_head
 if retry and git(root,'rev-parse',head+'^')!=remote_head:raise ValueError('HEAD is not remote main or its direct child')
 paths=sorted(set(paths))
 if not paths:raise ValueError('empty allowlist')
 for name in paths:
  rel=Path(name);p=root/rel
  if rel.is_absolute() or '..' in rel.parts or p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(root):raise ValueError('unsafe path '+name)
  if p.stat().st_size>5*1024*1024:raise ValueError('oversized file '+name)
  text=p.read_text(encoding='utf-8')
  if '\x00' in text or SECRET.search(text) or re.search(r'/ho' r'me/[^/\s\"\']+|/Us' r'ers/[^/\s\"\']+',text):raise ValueError('sensitive or non-text content '+name)
  r=subprocess.run(['git','check-ignore','-q','--',name],cwd=root,env={**os.environ,'GIT_LITERAL_PATHSPECS':'0'})
  if r.returncode==0:raise ValueError('ignored path '+name)
  if r.returncode!=1:raise RuntimeError('check-ignore failed '+name)
 if retry:
  committed=git(root,'diff','--name-only',remote_head,head).splitlines()
  if not committed or not set(committed)<=set(paths) or git(root,'diff','--name-only'):raise ValueError('unreviewed changes in pending commit or checkout')
 if dry_run:return {'status':'dry_run','head':head,'branch':branch,'files':len(paths),'retry':retry}
 if retry:
  git(root,'push','origin',head+':refs/heads/main')
  remote=git(root,'ls-remote','--heads','origin','refs/heads/main').split()[0]
  if remote!=head:raise RuntimeError('remote head differs after retry')
  git(root,'fetch','--no-tags','origin','refs/heads/main')
  if git(root,'rev-parse','FETCH_HEAD')!=head:raise RuntimeError('fetched remote differs')
  for name in committed:
   if git(root,'rev-parse',head+':'+name)!=git(root,'hash-object',name):raise RuntimeError('remote file differs: '+name)
  return {'status':'published','commit':head,'remote':remote,'files':len(committed),'url':'https://github.com/vertico-defi/btc-regime-moe/commit/'+head}
 git(root,'add','--',*paths)
 staged=git(root,'diff','--cached','--name-only').splitlines()
 if not staged:return {'status':'unchanged','commit':head,'remote':head}
 if not set(staged)<=set(paths):raise ValueError('staged files outside allowlist')
 git(root,'commit','-m',message)
 commit=git(root,'rev-parse','HEAD')
 if git(root,'rev-parse',commit+'^')!=head:raise ValueError('unexpected commit parent')
 git(root,'push','origin',commit+':refs/heads/main')
 remote=git(root,'ls-remote','--heads','origin','refs/heads/main').split()[0]
 if remote!=commit:raise RuntimeError('remote head differs after push')
 git(root,'fetch','--no-tags','origin','refs/heads/main')
 if git(root,'rev-parse','FETCH_HEAD')!=commit:raise RuntimeError('fetched remote differs')
 for name in staged:
  if git(root,'rev-parse',commit+':'+name)!=git(root,'hash-object',name):raise RuntimeError('remote file differs: '+name)
 return {'status':'published','commit':commit,'remote':remote,'files':len(staged),'url':'https://github.com/vertico-defi/btc-regime-moe/commit/'+commit}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--checkout',required=True);p.add_argument('--allowlist',required=True);p.add_argument('--message',default='Publish thesis research milestone');p.add_argument('--dry-run',action='store_true');a=p.parse_args()
 paths=json.loads(Path(a.allowlist).read_text());print(json.dumps(publish(a.checkout,paths,a.message,a.dry_run),indent=2))
if __name__=='__main__':
 try:main()
 except Exception as e: print(type(e).__name__+': '+str(e),file=sys.stderr);sys.exit(1)
