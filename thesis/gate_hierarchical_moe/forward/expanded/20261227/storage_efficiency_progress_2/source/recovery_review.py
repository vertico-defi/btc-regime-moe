"""Fail-closed review before restarting an expansion cohort after a crash.

This inspects only the expansion's own runtime directory and does not itself
start a worker or certify the complete interruption-recovery protocol.
"""
import json
from pathlib import Path
from scoped_cohort_journal import ScopedCohortJournal
ROOT=Path(__file__).resolve().parents[1]

def _review(folder,signature,scope):
 folder=Path(folder).absolute();base=ROOT/'runtime' if scope=='production' else ROOT/'tmp/synthetic' if scope=='synthetic' else None
 if base is None or (folder.parent!=base if scope=='production' else base not in folder.parents) or folder.resolve()!=folder or (folder/'paper.sqlite3').is_symlink() or not (folder/'paper.sqlite3').is_file():raise ValueError('unsafe or missing expansion journal')
 journal=ScopedCohortJournal(folder,signature,scope)
 try:
  if journal.db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('recovery journal integrity')
  row=journal.db.execute('SELECT id,first_slot,clean FROM sessions ORDER BY rowid DESC LIMIT 1').fetchone()
  if row is None or row[2] is not None:raise ValueError('last session was not an interrupted active session')
  if journal.restored_cohorts is None:raise ValueError('missing persisted cohort checkpoint')
  panel=folder/'panel.json'
  if row[1] is not None:
   if panel.is_symlink() or not panel.is_file():raise ValueError('missing operational panel at interrupted session')
   v=json.loads(panel.read_text());risk=v.get('risk',{})
   expected='PRODUCTION PAPER' if scope=='production' else 'SYNTHETIC ONLY'
   if v.get('scope')!=expected or risk.get('draining') is not False or risk.get('alerts')!=[] or v.get('faulted') is not False:raise ValueError('last panel indicates pressure or a fault')
   t=v.get('last_slot_ms')
   if type(t) is not int or journal.last is None or t>journal.last:raise ValueError('panel and durable checkpoint disagree')
  return {'status':'interrupted_journal_review_only','checkpoint_ms':journal.last,'cohorts':len(journal.restored_cohorts['cohorts']),'pending_cohorts':len(journal.restored_cohorts['pending']),'limits':'No live startup or end-to-end recovery is certified by this review.'}
 finally:journal.close()

def review(folder,signature):return _review(folder,signature,'production')
def review_synthetic(folder,signature):return _review(folder,signature,'synthetic')
