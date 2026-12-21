from pathlib import Path
import sys
from replay_stage import run_path
P=Path(__file__).resolve().parent
run_path(1,42,sys.argv[1],sys.argv[2],pilot_days=3,dest=P/'pilot/interrupted')
