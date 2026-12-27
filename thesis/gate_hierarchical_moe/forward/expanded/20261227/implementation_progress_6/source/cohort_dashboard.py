"""Terminal entry point for the expansion's own cohort journal."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import dashboard_tui,cohort_views
dashboard_tui.open_database=cohort_views.open_database
dashboard_tui.sample=cohort_views.sample
dashboard_tui.inspect=cohort_views.inspect
dashboard_tui.report=cohort_views.report
if __name__=='__main__':dashboard_tui.main()
