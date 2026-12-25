"""Deterministic parser checks; full guarded historical checks are separate."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import inspect_worker5a as inspector


def main():
    assert inspector.utc_ms('2025-01-01T00:00:00Z') == 1735689600000
    assert inspector.utc_ms('2026-01-01T00:00:00+00:00') == 1767225600000
    for bad in ('2025-01-01T00:00:00','2025-01-01T00:00:00+01:00'):
        try:inspector.utc_ms(bad)
        except ValueError:pass
        else:raise AssertionError('non-UTC or unzoned timestamp accepted')
    print('inspector timestamp parser tests passed')


if __name__=='__main__':main()
