"""Guard-owned entry point for the complete, resumable production graph."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import revision5b,scheduler5b
from context5b import Context
if __name__=='__main__':
 context=Context();revision5b.prepare(ROOT,context.guard);scheduler5b.run(ROOT,context)
