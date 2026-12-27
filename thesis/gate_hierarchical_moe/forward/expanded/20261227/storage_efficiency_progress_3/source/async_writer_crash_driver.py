"""Run the isolated synthetic writer-kill recovery test."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from async_writer_driver import main

if __name__ == '__main__':
    sys.argv.append('--crash')
    main()
