"""One locked supervisor for Phase 2 preflight, pilot, production and review."""
import datetime,json,os,uuid
from pathlib import Path
import phase2_freeze,phase2_run_paths,phase2_evaluate,phase2_report,phase2_package,phase2_publish
P=Path(__file__).resolve().parent.parent;OUT=P/'review'
EVAL=('annual_metrics.csv','linked_metrics.csv','annual_means.csv','linked_means.csv','daily_returns.csv.gz','entry_groups.csv','forecast_scores.csv','forecast_probes.csv','reliability.csv','match_summary.csv','trade_matching.csv','first_divergence.csv','gate_support.csv','paired.csv','paired_seed_year.csv','single_day_influence.csv','evaluation_checks.json')
def quarantine(names,label):
 existing=[OUT/n for n in names if (OUT/n).exists()]
 if not existing:return
 dest=P/'quarantine'/(label+'_'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex);dest.mkdir(parents=True,exist_ok=False)
 for p in existing:os.replace(p,dest/p.name)
def atomic(p,x):
 tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n');os.replace(tmp,p)
def main():
 phase2_run_paths.status('preflight',pid=os.getpid());_,fp=phase2_freeze.freeze();phase2_run_paths.status('configuration_frozen',config_sha256=fp,pid=os.getpid())
 receipt=P/'ARCHIVE_VERIFIED.json'
 if receipt.exists():
  d=json.loads(receipt.read_text());archive=P/phase2_package.NAME;assert archive.is_file() and phase2_package.sha(archive)==d['sha256'];phase2_package.audit(archive);publication=phase2_publish.publish();phase2_run_paths.status('complete',archive=d,github=publication);return
 phase2_run_paths.pilot();phase2_run_paths.production()
 marker=OUT/'EVALUATION_COMMIT.json'
 if marker.exists():
  d=json.loads(marker.read_text());assert d['config_sha256']==fp and set(d['sha256'])==set(EVAL)
  for name,h in d['sha256'].items():assert phase2_package.sha(OUT/name)==h,name
 else:
  quarantine(EVAL,'incomplete_evaluation');phase2_run_paths.status('evaluation_start');phase2_evaluate.evaluate();assert all((OUT/n).is_file() for n in EVAL);atomic(marker,{'status':'pass','config_sha256':fp,'sha256':{n:phase2_package.sha(OUT/n) for n in EVAL}})
 quarantine(('REPORT.md','results_section.tex','standalone.tex','standalone.pdf','standalone.log','standalone.aux'),'incomplete_report');phase2_run_paths.status('reporting');phase2_report.write();(P/'STATUS.md').write_text('# Phase 2 status\n\nAll 81 annual accounts and the paired evaluation have completed and been independently checked. Review archive verification and Git publication are in progress. See status.json and review/EVALUATION_COMMIT.json for details.\n');phase2_run_paths.status('scientific_results_complete',archive_pending=True,config_sha256=fp)
 partial=P/(phase2_package.NAME+'.partial')
 if partial.exists():
  dest=P/'quarantine'/('archive_partial_'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex);dest.mkdir(parents=True,exist_ok=False);os.replace(partial,dest/partial.name)
 archive=phase2_package.package();(P/'STATUS.md').write_text('# Phase 2 complete\n\nThe 81 annual accounts, 27 linked accounts, paired evaluation and compact archive have passed the recorded checks. See ARCHIVE_VERIFIED.json and review/REPORT.md. Git delivery is tracked separately in github_final_status.json.\n');phase2_run_paths.status('archive_verified',archive=archive);publication=phase2_publish.publish();phase2_run_paths.status('complete',archive=archive,github=publication);print('PHASE2_COMPLETE',json.dumps({'archive':archive,'github':publication}),flush=True)
if __name__=='__main__':
 try:main()
 except BaseException as e:
  phase2_run_paths.status('blocked',error_type=type(e).__name__,detail=str(e)[:1000],resume='run_phase2_remaining.sh');raise
