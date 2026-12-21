"""Integer UTC nanosecond boundary logic; no labels used for eligibility."""
SECOND_NS = 1_000_000_000
DELAY_NS = SECOND_NS // 10
HORIZON_NS = 600 * SECOND_NS
PURGE_NS = HORIZON_NS + 2 * DELAY_NS

def timing(decision_ns: int) -> dict:
    decision_ns = int(decision_ns)
    anchor = decision_ns + DELAY_NS
    end = anchor + HORIZON_NS
    return {'decision_ns': decision_ns, 'anchor_ns': anchor,
            'label_horizon_end_ns': end, 'possible_exit_ns': end + DELAY_NS}

def supervised_inside(decision_ns: int, boundary_ns: int) -> bool:
    return timing(decision_ns)['possible_exit_ns'] < int(boundary_ns)
