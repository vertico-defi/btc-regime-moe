"""Import the original inspector under isolated Python with explicit source path."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'phase5b_runner/src'))
import inspect5b
if __name__=='__main__': inspect5b.main(sys.argv[1:])
