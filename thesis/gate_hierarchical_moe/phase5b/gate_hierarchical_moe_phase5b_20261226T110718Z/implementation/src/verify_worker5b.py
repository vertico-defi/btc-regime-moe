"""Read-only acceptance command; writes only guard operational logs."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import verify5b
from context5b import Context
if __name__=='__main__':print(json.dumps(verify5b.verify(ROOT,Context().guard),sort_keys=True,allow_nan=False,indent=2))
