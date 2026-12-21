"""Slow reference first-hit label, indexed on the verified 100ms grid.

This is a test oracle only; grid provenance, candidate eligibility and split
handling are separate checks. Slot 0 is t, slot 1 is the entry t+100ms.
"""
import math

def first_hit(slots):
    if len(slots) < 2 or not math.isfinite(slots[1]) or slots[1] <= 0:
        return {'outcome': None, 'censor_reason': 'anchor_unavailable', 'hit_slot': None}
    anchor = slots[1]
    for i in range(2, 6002):
        if i >= len(slots) or not math.isfinite(slots[i]) or slots[i] <= 0:
            return {'outcome': None, 'censor_reason': 'missing_future_slot', 'hit_slot': None}
        if slots[i] >= 1.005 * anchor:
            return {'outcome': 'UP', 'censor_reason': None, 'hit_slot': i}
        if slots[i] <= .995 * anchor:
            return {'outcome': 'DOWN', 'censor_reason': None, 'hit_slot': i}
    return {'outcome': 'NEITHER', 'censor_reason': None, 'hit_slot': None}
