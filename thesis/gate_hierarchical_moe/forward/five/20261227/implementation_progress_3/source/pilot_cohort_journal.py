"""Five-policy isolated journals; no production enrollment is supported."""
from pathlib import Path
from cohort_journal import CohortJournal
ROOT=Path(__file__).resolve().parents[1]
ROSTER=('VOL','NET','FIX','GATE','REG')
class PilotCohortJournal(CohortJournal):
 def __init__(self,folder,signature,scope):
  folder=Path(folder).absolute();base=ROOT/('pilot' if scope=='pilot' else 'tmp/synthetic' if scope=='synthetic' else '__invalid__')
  if scope not in ('pilot','synthetic') or folder.parent!=base or folder.resolve()!=folder or tuple(signature.get('roster',()))!=ROSTER:raise ValueError('invalid five-policy pilot scope or roster')
  super().__init__(folder,signature,scope)
 def record_arm(self,state,plan):
  if tuple(plan.get('roster',()))!=ROSTER or plan.get('cohort_id')!='five':raise ValueError('pilot enrollment must contain exactly the fixed five policies')
  return super().record_arm(state,plan)
