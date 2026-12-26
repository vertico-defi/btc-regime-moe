#!/usr/bin/env python3
"""Publish verified history from a dedicated, exclusive Git checkout."""
import argparse
import fcntl
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
try:
    from .exporter import export, MIN_FREE
except ImportError:
    from exporter import export, MIN_FREE
ROOT=Path(__file__).resolve().parents[1]
PREFIX='public/data/history/'
REMOTE='https://github.com/vertico-defi/crypto-research-portfolio'

def git(repo,*args,check=True):
    p=subprocess.run(['git',*args],cwd=repo,env={**os.environ,'GIT_TERMINAL_PROMPT':'0'},capture_output=True,text=True,timeout=120)
    if check and p.returncode:raise RuntimeError('git '+args[0]+' failed: '+p.stderr.strip()[:500])
    return p.stdout.rstrip('\n')

def verify_remote(repo,expected):
    for args in (('remote','get-url','--all','origin'),('remote','get-url','--all','--push','origin')):
        urls=git(repo,*args).splitlines()
        if len(urls)!=1 or urls[0].removesuffix('.git')!=expected.removesuffix('.git'):raise ValueError('unexpected Git destination')

def changes(repo):
    return git(repo,'status','--porcelain=v1','--untracked-files=all').splitlines()

def publish(repo,db,expected=REMOTE):
    repo=Path(repo)
    if shutil.disk_usage(repo).free<MIN_FREE:raise RuntimeError('disk reserve guard: less than 20 GiB available')
    verify_remote(repo,expected)
    if git(repo,'branch','--show-current')!='main':raise ValueError('archive checkout must be on main')
    initial=changes(repo)
    if any(not x[3:].startswith(PREFIX) or ' -> ' in x for x in initial):raise ValueError('archive checkout has unrelated changes; preserve and inspect it')
    git(repo,'fetch','--no-tags','origin','main')
    remote=git(repo,'rev-parse','FETCH_HEAD');head=git(repo,'rev-parse','HEAD')
    if head!=remote:
        if initial:raise ValueError('archive checkout has pending changes and remote moved; preserve and inspect it')
        ahead=git(repo,'rev-list','--count',f'{remote}..{head}')
        behind=git(repo,'rev-list','--count',f'{head}..{remote}')
        if ahead=='0':git(repo,'merge','--ff-only','FETCH_HEAD')
        else:
            base=git(repo,'merge-base',head,remote)
            files=git(repo,'diff','--name-only',f'{base}..{head}').splitlines()
            if not files or any(not f.startswith(PREFIX) for f in files):raise ValueError('pending local commit contains unrelated paths')
            if behind!='0':
                try:git(repo,'rebase','FETCH_HEAD')
                except RuntimeError:
                    git(repo,'rebase','--abort',check=False)
                    raise RuntimeError('archive rebase conflicted; preserve the pending commit and investigate')
                head=git(repo,'rev-parse','HEAD')
            git(repo,'push','origin','HEAD:refs/heads/main')
            actual=git(repo,'ls-remote','origin','refs/heads/main').split()
            if not actual or actual[0]!=head:raise ValueError('remote head verification failed')
            return {'status':'retried','commit':head}
    out=repo/'public/data/history';out.parent.mkdir(parents=True,exist_ok=True)
    count,_=export(db,out)
    dirty=changes(repo)
    manifest=json.loads((out/'manifest.json').read_text())
    expected_paths={PREFIX+'manifest.json',*(PREFIX+part['file'] for part in manifest['partitions'])}
    if any(x[3:] not in expected_paths for x in dirty):raise ValueError('unexpected changes in archive checkout')
    if not dirty:return {'status':'unchanged','observations':count}
    paths=[line[3:] for line in dirty]
    if any(' -> ' in x or '\n' in x for x in paths):raise ValueError('unexpected archive path')
    git(repo,'add','--',*paths)
    staged=git(repo,'diff','--cached','--name-only').splitlines()
    if not staged or any(not x.startswith(PREFIX) for x in staged):raise ValueError('staged paths outside archive')
    git(repo,'commit','-m','Update verified research history')
    head=git(repo,'rev-parse','HEAD');git(repo,'push','origin','HEAD:refs/heads/main')
    actual=git(repo,'ls-remote','origin','refs/heads/main').split()
    if not actual or actual[0]!=head:raise ValueError('remote head verification failed')
    return {'status':'published','commit':head,'observations':count,'files':len(staged)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=ROOT/'archive/site');p.add_argument('--db',type=Path,default=ROOT/'archive/private/archive.sqlite3');a=p.parse_args()
    lock=ROOT/'archive/private/publish.lock';lock.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with lock.open('w') as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError('archive publication already running')
        print(json.dumps(publish(a.repo,a.db)))
if __name__=='__main__':main()
