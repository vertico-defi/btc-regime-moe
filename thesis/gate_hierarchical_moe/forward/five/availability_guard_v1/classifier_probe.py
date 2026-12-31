"""Reproduce ambiguous same-invocation evidence without obtaining a grant or dispatching a service."""
import json
from pathlib import Path
import sys


def compare(integration):
    sys.path.insert(0, str(integration / "recovery"))
    from test_recover import INV, incident
    from recover import assess_incident, GUARD_PREFIX
    now = 3600000010
    clean, guard, denial = incident(["swap_activity"])
    denial = dict(denial, __MONOTONIC_TIMESTAMP="5")
    cases = {
        "single_resource": [clean, guard, denial],
        "later_ownership_failure": [clean, guard, dict(guard, __MONOTONIC_TIMESTAMP="3",
                                                       MESSAGE=GUARD_PREFIX + repr(["lost_ownership"])), denial],
        "later_warning_only": [clean, guard, dict(guard, __MONOTONIC_TIMESTAMP="3",
                                                  MESSAGE=GUARD_PREFIX + "[]"), denial],
        "clean_after_only_guard": [guard, dict(clean, __MONOTONIC_TIMESTAMP="3"), denial],
        "malformed_guard": [clean, dict(guard, MESSAGE=GUARD_PREFIX + "invalid"), denial],
    }
    out = {}
    for key, rows in cases.items():
        try:
            out[key] = assess_incident(rows, INV, now).reason
        except (ValueError, SyntaxError) as exc:
            out[key] = type(exc).__name__
    return out


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]).resolve()), indent=2))
