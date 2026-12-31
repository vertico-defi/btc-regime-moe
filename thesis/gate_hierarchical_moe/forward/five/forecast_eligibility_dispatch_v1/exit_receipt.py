"""Small private exit receipt for the scheduled comparison service."""
from pathlib import Path
import json
import os
import subprocess
import time

NAME = "gate-eligibility24-20270101.service"
here = Path(__file__).resolve().parent
result = {k:os.getenv(k) for k in ("SERVICE_RESULT","EXIT_CODE","EXIT_STATUS","INVOCATION_ID")}
result["utc_ns"] = time.time_ns()
properties = ["CPUUsageNSec", "MemoryPeak", "IOReadBytes", "IOWriteBytes", "ExecMainStartTimestamp", "ExecMainExitTimestamp"]
out = subprocess.check_output(["systemctl","--user","show",NAME,*["--property="+p for p in properties]], text=True)
result["accounting"] = dict(line.split("=",1) for line in out.splitlines() if "=" in line)
# A later refused invocation must never replace a receipt from the original invocation.
path = here/"private"/("exit-"+os.environ["INVOCATION_ID"]+".json")
with path.open("x") as f:
    json.dump(result,f)
    f.flush()
    os.fsync(f.fileno())
