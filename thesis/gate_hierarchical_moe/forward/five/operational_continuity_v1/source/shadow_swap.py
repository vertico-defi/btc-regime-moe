"""Offline proposed parent-guard behavior. No service imports, I/O or activation path."""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Observation:
    seconds: float
    swap_in_bytes: int
    swap_out_bytes: int
    available_kib: int
    memory_psi: tuple
    io_psi: tuple
    alerts: tuple
    warnings: tuple
    lifecycle_and_feed_verified: bool
    # In a disposable rehearsal the child must attest the admission veto for THIS event.
    matching_child_veto: bool


class ShadowGuard:
    """Compare decisions in one established, identity-verified worker session."""
    def __init__(self):
        self.previous_time = None
        self.last_pulse = None
        self.first_healthy = None
        self.probation = False
        self.quiet_samples = 0
        self.drained = False

    def observe(self, obs):
        outcome = self._evaluate(obs)
        if outcome == "drain":
            self.drained = True
        self.previous_time = obs.seconds
        return outcome

    def _evaluate(self, obs):
        if self.drained or type(obs.seconds) not in (int,float) or not math.isfinite(obs.seconds) or obs.seconds < 0:
            return "drain"
        if self.previous_time is not None and not 0 < obs.seconds - self.previous_time <= 4:
            return "drain"
        if (type(obs.warnings) is not tuple or obs.warnings or type(obs.alerts) is not tuple
                or obs.lifecycle_and_feed_verified is not True or any(a != "swap_activity" for a in obs.alerts)):
            return "drain"
        if not all(type(v) is int and v >= 0 for v in (obs.swap_in_bytes, obs.swap_out_bytes, obs.available_kib)):
            return "drain"
        for psi, some, full in ((obs.memory_psi, 5, 1), (obs.io_psi, 20, 5)):
            if (type(psi) is not tuple or len(psi) != 2 or any(type(v) not in (int,float) or not math.isfinite(v) or v < 0 for v in psi)
                    or psi[0] >= some or psi[1] >= full):
                return "drain"
        if obs.available_kib < (4 if self.probation else 2) * 1024**2:
            return "drain"
        if obs.alerts or obs.swap_in_bytes or obs.swap_out_bytes:
            if (self.previous_time is None or obs.alerts != ("swap_activity",) or obs.matching_child_veto is not True
                    or obs.swap_out_bytes or not 0 < obs.swap_in_bytes <= 32768
                    or obs.available_kib < 4 * 1024**2
                    or self.last_pulse is not None and obs.seconds - self.last_pulse <= 10):
                return "drain"
            self.last_pulse = obs.seconds
            self.first_healthy = None
            self.probation = True
            self.quiet_samples = 0
            return "collect with entries blocked"
        if self.probation:
            if self.first_healthy is None:
                self.first_healthy = obs.seconds
            self.quiet_samples += 1
            if self.quiet_samples < 3 or obs.seconds - self.first_healthy < 6:
                return "collect with entries blocked"
            self.probation = False
        return "existing admission checks"
