"""Read-only terminal commands for an enrolled expansion or synthetic fixture."""
import argparse,collections,json,os,sys,time,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));import cohort_views

def folder_for(fixture):
 if fixture:
  folder=Path(fixture).absolute();base=ROOT/'tmp/synthetic'
  if base not in folder.parents or folder.resolve()!=folder:raise ValueError('fixture must be inside the synthetic workspace')
  return folder
 state=ROOT/'runtime/supervisor.json'
 if state.is_symlink() or not state.is_file():raise ValueError('no expansion production cohort has been enrolled')
 folder=Path(json.loads(state.read_text())['folder']).absolute();base=ROOT/'runtime'
 if folder.parent!=base or folder.resolve()!=folder:raise ValueError('unsafe runtime folder')
 return folder

def resolve_account(db,policy,cohort=None):
 raw=db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone()
 if not raw:raise ValueError('no account checkpoint')
 state=json.loads(zlib.decompress(raw[0]));matches=[]
 for cid,c in state['cohort_index'].items():
  if (cohort is None or cid==cohort) and policy in c['roster']:matches.append(json.dumps([cid,policy],ensure_ascii=True,separators=(',',':')))
 if len(matches)!=1:raise ValueError('account not found or ambiguous; specify --cohort')
 return matches[0]

def traces(folder,account,cohort,limit,entries_only=False):
 if limit<1 or limit>100:raise ValueError('last must be between 1 and 100')
 db=cohort_views.open_database(folder)
 try:
  ident=resolve_account(db,account,cohort);rows=[]
  for (t,) in db.execute('SELECT t FROM decisions ORDER BY t DESC'):
   try:v=cohort_views.inspect(folder,ident,t)
   except ValueError:continue
   if entries_only and not any(e.get('event')=='entry' for e in v['events']):continue
   rows.append(v)
   if len(rows)>=limit:break
  return rows
 finally:db.close()

def main():
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
 view=sub.add_parser('view');view.add_argument('--phase');view.add_argument('--seed',type=int);view.add_argument('--focus');view.add_argument('--once',action='store_true');view.add_argument('--fixture')
 report=sub.add_parser('report');report.add_argument('--phase');report.add_argument('--common',action='store_true');report.add_argument('--group',choices=('expansion',),default='expansion');report.add_argument('--fixture')
 trace=sub.add_parser('trace');trace.add_argument('--account',required=True);trace.add_argument('--cohort');trace.add_argument('--last',type=int,default=10);trace.add_argument('--entries-only',action='store_true');trace.add_argument('--fixture')
 comp=sub.add_parser('compare');comp.add_argument('--left',required=True);comp.add_argument('--right',required=True);comp.add_argument('--cohort');comp.add_argument('--changed-only',action='store_true');comp.add_argument('--last',type=int,default=10);comp.add_argument('--fixture')
 logs=sub.add_parser('logs');logs.add_argument('--follow',action='store_true');logs.add_argument('--fixture')
 args=p.parse_args();folder=folder_for(args.fixture)
 if args.command=='logs':
  fd=os.open(folder/'worker.log',os.O_RDONLY|os.O_NOFOLLOW)
  with os.fdopen(fd,'r',errors='replace') as stream:
   for line in collections.deque(stream,maxlen=50):print(line,end='',flush=True)
   while args.follow:
    line=stream.readline()
    if line:print(line,end='',flush=True)
    else:time.sleep(1)
  return
 if args.command=='view':
  terms=[x for x in (args.phase,('e'+str(args.seed)) if args.seed is not None else None,args.focus) if x];cmd=[sys.executable,'-I','-B',str(HERE/'cohort_dashboard.py'),str(folder),'--filter',' '.join(terms)]
  if args.once:cmd.append('--json-once')
  os.execv(sys.executable,cmd)
 elif args.command=='report':
  result=cohort_views.report(folder)
  if args.phase:
   result['accounts']=[x for x in result['accounts'] if json.loads(x['key'])[1].startswith(args.phase+'.')];result['matched_date_presets']=[x for x in result['matched_date_presets'] if x['comparison'].startswith(args.phase+' ')];result['matched_seed_dispersion']=[x for x in result['matched_seed_dispersion'] if x['comparison'].startswith(args.phase+' ')]
  if args.common:result={k:v for k,v in result.items() if k!='accounts'}
 elif args.command=='trace':result={'scope':'OWN COHORT DECISIONS','records':traces(folder,args.account,args.cohort,args.last,args.entries_only)}
 else:
  if args.last<1 or args.last>100:raise ValueError('last must be between 1 and 100')
  db=cohort_views.open_database(folder)
  try:
   left=resolve_account(db,args.left,args.cohort);right=resolve_account(db,args.right,args.cohort)
   if json.loads(left)[0]!=json.loads(right)[0]:raise ValueError('comparisons require the same cohort')
   rows=[]
   for (t,) in db.execute('SELECT t FROM decisions ORDER BY t DESC'):
    try:a=cohort_views.inspect(folder,left,t);b=cohort_views.inspect(folder,right,t)
    except ValueError:continue
    ca=a['prediction']['call'];cb=b['prediction']['call']
    if args.changed_only and ca==cb:continue
    rows.append({'timestamp_ms':t,'left':a,'right':b,'calls_differ':ca!=cb})
    if len(rows)>=args.last:break
   result={'scope':'OWN SAME-COHORT COMPARISON','records':rows}
  finally:db.close()
 print(json.dumps(result,sort_keys=True,allow_nan=False))
if __name__=='__main__':
 try:main()
 except (OSError,ValueError,TypeError,KeyError) as exc:raise SystemExit('EXPANSION_VIEW_UNAVAILABLE: '+str(exc))
