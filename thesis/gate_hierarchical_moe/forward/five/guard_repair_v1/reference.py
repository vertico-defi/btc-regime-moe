"""Authenticate previously accepted aggregate evidence without running historical trials."""
from pathlib import Path
import json,subprocess
def show(base):
    checkout=base/'publication-checkout'
    prefix='thesis/gate_hierarchical_moe/forward/five/'
    for commit,folder,rel in [
        ('3fa818fdd76134a67e0f516614ae8ad88ad9ec66','availability_guard_20261231','availability_guard_v1/availability.json'),
        ('4c7fa51a17a855903b32087cce6d459af35eaac0','guard_20261231T090904Z','availability_guard_protocol_v2/availability-fixed.json'),
        ('4c7fa51a17a855903b32087cce6d459af35eaac0','guard_20261231T090904Z','availability_guard_protocol_v2/fixture-results.json')]:
        local=(base/folder/Path(rel).name).read_bytes()
        assert local==subprocess.check_output(['git','-C',str(checkout),'show',commit+':'+prefix+rel])
