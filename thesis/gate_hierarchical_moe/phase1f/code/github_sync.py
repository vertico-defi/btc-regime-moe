"""Scoped, resumable GitHub publishing. Never push arbitrary uncommitted changes."""
import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys

MARK = '<!-- TradingUni thesis GitHub delivery -->'
POLICY = MARK + """
## Trading thesis delivery

For TradingUni thesis work, publish completed milestones to this project's
verified GitHub upstream. Include the relevant source, configuration, protocol,
tests, documentation, plots and compact aggregate results. Check the actual
diff and keep unrelated edits and user staging intact. Do not publish
credentials, raw market data, per-origin forecasts, full ledgers, checkpoints,
private notes, runtime logs, environments or generated caches. Respect ignore
rules and any narrower instructions in the current request.

Use a normal fast-forward push. Verify the commit on the remote branch.
Report the branch and commit hash, or name the exact blocker and outstanding
files. Never force-push, change repository visibility or create another remote
to work around access restrictions. Keep a local copy if publishing fails.
"""
TABLES = set("""
annual_metrics linked_metrics linked_means annual_means linked_seed_means
annual_existing linked_existing daily_returns
entry_groups entry_groups_linked forecast_scores forecast_scores_linked
match_means match_linked match_summary trade_matching trade_matching_linked
transitions transitions_linked first_divergence paired paired_seed_year
historical_reconciliation old_reconciliation historical_checks accounting_checks
original_reconciliation hybrid_reconciliation
""".split())
SOURCE = {'.py', '.sh'}
CODE_DOCS = {'PROTOCOL.md','README.md','GITHUB.md','AMENDMENTS.md','requirements.txt',
             'protocol.json','config.json','CONFIG_FROZEN.json','analysis_plan.json'}
REVIEW_DOCS = {'REPORT.md','results_section.tex','attribution_notes.md'}
SENSITIVE = re.compile(
    r'-----BEGIN (?:OPENSSH |RSA |EC |DSA |ENCRYPTED )?PRIVATE KEY-----|'
    r'(?:gh[pousr]_|github_pat_|sk-(?:proj-)?)[a-zA-Z0-9_-]{20,}|AKIA[A-Z0-9]{16}|'
    r'https?://[^/\s]+:[^/\s]+@|'
    r'(?i:\b(?:access_token|api_key|password|private_key|client_secret)\b)[\x22\x27]?\s*[:=]\s*[\x22\x27][^\x22\x27\s]{6,}')
MSG = 'TradingUni Phase 1F | '

class Pending(Exception):
    pass

def need(ok, reason):
    if not ok:
        raise Pending(reason)

def github(url):
    m = re.fullmatch(r'(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([\w.-]+)/([\w.-]+)', url)
    need(m, 'Expected one existing GitHub remote without embedded secrets')
    return m[1] + '/' + m[2].removesuffix('.git')

def safe_text(data):
    need(len(data) <= 5*1024**2 and b'\x00' not in data, 'Non-text or oversized candidate')
    value = data.decode('utf-8')
    need(not SENSITIVE.search(value), 'Possible credential in a tracked candidate. Review locally')
    return value

def git(root, *args, codes=(0,), raw=False):
    env = {k:v for k,v in os.environ.items() if not k.startswith(('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR'))}
    env.update(GIT_TERMINAL_PROMPT='0', GIT_LITERAL_PATHSPECS='1', GIT_OPTIONAL_LOCKS='0')
    if args[0]=="check-ignore": env.pop("GIT_LITERAL_PATHSPECS",None)
    p = subprocess.run(['git', *args], cwd=root, env=env, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90)
    if p.returncode not in codes:
        reason = {'push':'normal push failed. Inspect permissions, protections or remote updates',
                  'fetch':'upstream fetch failed. Check access and authentication',
                  'commit':'commit failed. Check author identity, signing and repository hooks',
                  'ls-remote':'remote verification failed. Check network and branch',
                  'rev-parse':'repository or branch is unavailable'}.get(args[0],'inspect the repository locally')
        raise Pending('git '+args[0]+': '+reason)
    return p.stdout if raw else p.stdout.decode().strip()

def scans(work,stage):
    for directory in [work/'code', work/'code'/'baseline', work/'review']:
        if not directory.exists():
            continue
        need(not directory.is_symlink() and directory.resolve().is_relative_to(work), 'Unexpected symlink in output tree')
        for p in sorted(directory.iterdir()):
            n=p.name
            if directory == work/'code':
                take = (p.suffix in SOURCE and re.fullmatch(r'[A-Za-z0-9_]+\.(?:py|sh)',n)) or n in CODE_DOCS
            else:
                take = (p.suffix=='.csv' and p.stem in TABLES) or n in REVIEW_DOCS
                if directory == work/'code'/'baseline' and n=='compact_checks.json':
                    take=True
                if directory == work/'review':
                    if stage!='results':
                        take=False
                    if stage in ('progress','results') and n in ('pilot_check.json','original_reconciliation.csv'):
                        take=True
            if re.search(r'(?i)(?:^|_)(?:credentials?|private|secret|keys?|tokens?|localsettings|passwords?)(?:_|\.)',n):
                take=False
            if take:
                need(not p.is_symlink() and p.is_file(),'Nonregular candidate')
                yield p
    for candidate in ('CONFIG_FROZEN.json','AMENDMENTS.md'):
        p=work/candidate
        if p.is_file():
            need(not p.is_symlink(),'Unexpected configuration link')
            yield p
    if (work/'run_phase1f.sh').is_file():
        need(not (work/'run_phase1f.sh').is_symlink(),'Unexpected launcher link')
        yield work/'run_phase1f.sh'

def publish(work,stage,status):
    need(stage in ('implementation','progress','results'), 'Unknown publication stage')
    root=work.parent.parent
    need(root.name=='TradingUni' and work.parent.name=='experiments' and
         re.fullmatch('gate_hierarchical_moe_phase1f_[0-9TZ_]+',work.name),
         'Use the actual timestamped TradingUni experiment workspace')
    g=lambda *args,**kw: git(root,*args,**kw)
    need(Path(g('rev-parse','--show-toplevel')).resolve()==root,'Check TradingUni Git root')
    branch=g('symbolic-ref','-q','--short','HEAD')
    head=g('rev-parse','HEAD')
    remote=g('config','--get','branch.'+branch+'.remote',codes=(0,1))
    ref=g('config','--get','branch.'+branch+'.merge',codes=(0,1))
    need(remote and re.fullmatch(r'[\w.-]+',remote) and not remote.startswith(('-','.'))
         and ref.startswith('refs/heads/') and '\n' not in ref, 'Existing branch needs a configured GitHub upstream')
    fetch=github(g('remote','get-url','--all',remote))
    target=github(g('remote','get-url','--push','--all',remote))
    need(fetch.casefold()==target.casefold(),'Fetch and push target differ')
    need(g('config','--bool','--get','remote.'+remote+'.mirror',codes=(0,1))!='true','Mirror remote rejected')
    status.update(repository=target,branch=ref[11:],local_branch=branch)
    for name in ('MERGE_HEAD','CHERRY_PICK_HEAD','REVERT_HEAD','rebase-merge','rebase-apply','BISECT_LOG'):
        need(not (root/g('rev-parse','--git-path',name)).exists(),'Git operation in progress')
    paths=[]
    def include(p):
        rel=str(p.relative_to(root))
        if p.stat().st_size>5*1024**2:
            status['excluded'].append(rel)
            return
        data=p.read_bytes()
        try:
            safe_text(data)
        except (Pending,UnicodeError):
            status['excluded'].append(rel)
            return
        if g('check-ignore','--no-index','--',rel,codes=(0,1)):
            status['ignored'].append(rel)
            return
        paths.append(rel)
    for p in scans(work,stage):
        include(p)
    need(paths,'No eligible experiment files. Check ignore rules')
    staged=set(g('diff','--cached','--name-only','-z',raw=True).decode().split('\0'))
    need(staged.isdisjoint(paths), 'Staged changes in selected paths need review')
    agents=root/'AGENTS.md'
    if agents.is_symlink() or g('status','--porcelain','--','AGENTS.md'):
        # Never stage someone else's uncommitted instructions.
        status['policy']='existing pending instructions left untouched'
    elif g('check-ignore','--no-index','--','AGENTS.md',codes=(0,1)):
        status['policy']='ignored repository instructions left untouched'
    else:
        text=agents.read_text() if agents.exists() else ''
        if MARK in text:
            status['policy']='already present'
            paths.append('AGENTS.md')
        elif re.search(r'(?im)^(?=.*(?:git push|\bpush(?:ing)?\b|publish|upload))(?=.*(?:only via|only to|pull request|protected branch|review first|must not|do not|never)).*$',text):
            status['policy']='existing Git instructions require local reconciliation'
            raise Pending('Review existing branch or publication requirements before GitHub delivery')
        elif re.search(r'(?i)\b(?:push|publish|github|remote|commit|upload|transmit|sharing|external|do not modify|never modify)\w*\b',text) or SENSITIVE.search(text):
            status['policy']='existing Git instructions require local reconciliation'
        else:
            status['policy']='append'
            paths.append('AGENTS.md')
    def live():
        values=g('ls-remote','--heads',remote,ref).split()
        need(len(values)==2 and values[1]==ref,'Expected existing upstream branch')
        return values[0]
    upstream=live()
    if upstream!=head:
        g('fetch','--no-tags','--no-write-fetch-head','--no-recurse-submodules',remote,ref)
        need(g('merge-base',upstream,head)==upstream,'Local branch is behind or diverged. No rebase or force push')
        # Retry only previously generated commits for exactly this work.
        for rev in g('rev-list',upstream+'..'+head).splitlines():
            need(g('show','-s','--format=%s',rev).startswith(MSG+work.name+' | '),
                 'Unpublished commits require scoped review before pushing')
            files=set(g('diff-tree','--no-commit-id','--name-only','-r',rev).splitlines())
            need(files and files.issubset(paths),'Pending changes extend beyond this work')
            for path in files:
                safe_text(g('show',rev+':'+path,raw=True))
    if status['policy']=='append':
        old=agents.read_text() if agents.exists() else ''
        need(old==text,'Instructions changed during verification')
        with agents.open('a' if agents.exists() else 'x') as out:
            out.write(('\n\n' if text else '')+POLICY)
        status['policy']='added'
    need(g('rev-parse','HEAD')==head and g('symbolic-ref','--short','HEAD')==branch,'Local branch changed')
    status['selected']=paths
    staged_now=set(g('diff','--cached','--name-only','-z',raw=True).decode().split('\0'))
    need(staged_now.isdisjoint(paths), 'Staging changed during upstream verification')
    if g('status','--porcelain','--untracked-files=all','--',*paths):
        # Stage a bounded list. --only preserves existing unrelated staging.
        g('add','--',*paths)
        for path in paths:
            safe_text(g('show',':'+path,raw=True))
        if g('diff','--cached','--name-only','--',*paths):
            g('commit','--only','-m',MSG+work.name+' | '+stage,'--',*paths)
            new=g('rev-parse','HEAD')
            need(g('rev-parse',new+'^')==head,'Unexpected commit parent')
            files=set(g('diff','--name-only',head,new).splitlines())
            need(files and files.issubset(paths),'Unexpected files added by repository hooks')
            for p in files:
                safe_text(g('show',new+':'+p,raw=True))
            head=new
    status['commit']=head
    if upstream!=head:
        g('push','--no-follow-tags','--recurse-submodules=no',remote,head+':'+ref)
    need(live()==head,'Remote head does not match local commit')
    status['status']='pushed' if upstream!=head else 'verified'
    status['verified_remote_commit']=head
    status['commit_url']='https://github.com/'+target+'/commit/'+head

def sync(work:Path,stage:str):
    """Always return and persist a redacted status, independent of scientific status."""
    work=Path(work).resolve()
    status={'stage':stage,'status':'pending','ignored':[],'excluded':[]}
    try:
        publish(work,stage,status)
    except Pending as err:
        status['reason']=str(err)
    except Exception as err:
        status['reason']=type(err).__name__+' during GitHub publication. Inspect locally'
    status['timestamp_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    dest=work/'github_status.json'
    tmp=dest.with_name('github_status.tmp')
    tmp.write_text(json.dumps(status,indent=2)+'\n')
    os.replace(tmp,dest)
    print('GITHUB',stage,status['status'],status.get('reason',status.get('commit_url','')),flush=True)
    return status

if __name__=='__main__':
    directory=Path(__file__).resolve().parent.parent
    s=sync(directory,sys.argv[1] if len(sys.argv)>1 else 'results')
    raise SystemExit(1 if s['status']=='pending' else 0)
