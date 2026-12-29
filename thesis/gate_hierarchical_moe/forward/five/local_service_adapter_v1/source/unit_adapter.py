"""Bound systemd user-unit operations. Each mutation requires an action grant."""
from pathlib import Path
import hashlib
import os
import pwd
import subprocess
import time

SAFE_STOP = b"[Service]\nRestart=no\nSendSIGKILL=no\nTimeoutStopSec=infinity\nKillMode=control-group\nKillSignal=SIGTERM\n"


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def ctl(*args):
    return subprocess.run(['/usr/bin/systemctl', '--user', *args], check=True,
                          capture_output=True, text=True, timeout=15).stdout


def show(name):
    fields = ('Id LoadState ActiveState SubState MainPID FragmentPath DropInPaths '
              'UnitFileState Job InvocationID KillMode KillSignal SendSIGKILL '
              'TimeoutStopUSec Restart ExecStop ExecStopPost TriggeredBy Triggers '
              'NeedDaemonReload ControlGroup Result').split()
    output = ctl('show', name, '--property=' + ','.join(fields))
    return dict(line.split('=', 1) for line in output.splitlines() if '=' in line)


def sync_dir(path):
    fd = os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def create(path, data):
    with path.open('xb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    sync_dir(path.parent)


def startup_links(path):
    # Refuse nonstandard activation links rather than let disable remove them.
    return sorted(str(p.relative_to(path.parent)) for p in path.parent.rglob('*')
                  if p.is_symlink() and p.resolve()==path)


class Units:
    def __init__(self, names, records, authorize):
        self.names = names
        self.records = records
        self.authorize = authorize
        self.base = Path(pwd.getpwuid(os.getuid()).pw_dir)/'.config/systemd/user'

    def override(self, role):
        return self.base/(self.names[role] + '.d')/'90-five-retirement.conf'

    def check(self, role):
        name = self.names[role]
        record = self.records[role]
        state = show(name)
        path = self.base/name
        require(state['Id'] == name and state['LoadState'] == 'loaded' and
                state['FragmentPath'] == str(path) and path.resolve() == path and
                sha(path) == record['sha256'], 'unit identity changed: ' + name)
        drop = self.override(role)
        require(drop.resolve() == drop and state['DropInPaths'] in ('', str(drop)) and
                (not drop.exists() or drop.read_bytes() == SAFE_STOP) and
                state['NeedDaemonReload'] == 'no' and not state['Job'],
                'unreconciled configuration or service job: ' + name)
        return state

    def prepare(self, role):
        self.authorize('prepare', role)
        state = self.check(role)
        require(state['InvocationID'] == self.records[role]['invocation'] and
                state['ActiveState'] == 'active' and not state['DropInPaths'] and
                state['UnitFileState'] == self.records[role]['enabled'],
                'service generation changed: ' + role)
        if 'links' in self.records[role]:
            require(startup_links(self.base/self.names[role])==self.records[role]['links'],
                    'startup links changed before retirement')
        if self.names[role].endswith('.service'):
            require(not state['TriggeredBy'] and not state.get('ExecStop') and
                    not state.get('ExecStopPost'), 'unsupported service stop hooks')
            drop = self.override(role)
            drop.parent.mkdir(mode=0o700, exist_ok=True)
            create(drop, SAFE_STOP)
            ctl('daemon-reload')
        if state['UnitFileState'] == 'enabled':
            ctl('disable', self.names[role])
        require(self.check(role)['UnitFileState'] == 'disabled', 'autostart still enabled')

    def stop(self, role, boundary):
        self.authorize('stop', role)
        state = self.check(role)
        require(state['UnitFileState'] == 'disabled' and state['ActiveState'] == 'active' and
                state['InvocationID'] == self.records[role]['invocation'], 'unexpected incarnation')
        if self.names[role].endswith('.service'):
            require(state['Restart'] == 'no' and state['KillSignal'] == '15' and
                    state['KillMode'] == 'control-group' and state['SendSIGKILL'] == 'no' and
                    state['TimeoutStopUSec'] == 'infinity' and not state.get('ExecStop') and
                    not state.get('ExecStopPost'), 'unsafe effective stop')
        boundary()
        ctl('--no-block', 'stop', self.names[role])
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            state = show(self.names[role])
            if state['ActiveState'] == 'inactive' and not state['Job']:
                self.inactive(role)
                return
            time.sleep(.1)
        raise TimeoutError('indeterminate stop, no escalation: ' + role)

    def inactive(self, role, *, restoring=False):
        state = self.check(role)
        allowed = {'disabled'}
        if restoring:
            allowed.add(self.records[role]['enabled'])
        require(state['ActiveState'] == 'inactive' and state['SubState'] == 'dead' and
                state.get('MainPID','0') == '0' and state['UnitFileState'] in allowed and
                state.get('Result','success') == 'success', 'retirement uncertain: ' + role)
        group = state.get('ControlGroup')
        if group:
            path = Path('/sys/fs/cgroup')/group.lstrip('/')
            require(not any(p.read_text().strip() for p in path.rglob('cgroup.procs')),
                    'nonempty retired cgroup')

    def reconcile_override(self,role):
        # A crash can land between the exclusive drop-in write and daemon-reload.
        state=show(self.names[role])
        if state['NeedDaemonReload']!='yes':return
        path=self.base/self.names[role]
        drop=self.override(role)
        self.authorize('restore',role)
        require(not state['Job'] and state['FragmentPath']==str(path) and
                path.resolve()==path and sha(path)==self.records[role]['sha256'] and
                drop.resolve()==drop and (not drop.exists() or drop.read_bytes()==SAFE_STOP) and
                (not drop.parent.exists() or set(drop.parent.iterdir())<={drop}),
                'ambiguous interrupted configuration write')
        ctl('daemon-reload')
        self.check(role)

    def restore(self, role,prior=False):
        self.authorize('restore', role)
        state = self.check(role)
        require(state['ActiveState'] in ('inactive','active'), 'ambiguous rollback state')
        if state['ActiveState'] == 'active':
            require(state['InvocationID'] == self.records[role]['invocation'] or
                    (prior and not state['DropInPaths'] and state['UnitFileState']==self.records[role]['enabled']),
                    'unexpected restart')
        else:
            self.inactive(role, restoring=prior)
        drop = self.override(role)
        if drop.exists():
            require(drop.read_bytes() == SAFE_STOP, 'unexpected override')
            drop.unlink()
            sync_dir(drop.parent)
            if not self.records[role]['original_dropdir']:
                drop.parent.rmdir()
                sync_dir(drop.parent.parent)
            ctl('daemon-reload')
        if self.records[role]['enabled'] == 'enabled':
            ctl('enable', self.names[role])
        if state['ActiveState'] == 'inactive':
            ctl('start', self.names[role])
        recovered = self.check(role)
        require(recovered['ActiveState'] == 'active' and not recovered['DropInPaths'] and
                recovered['UnitFileState'] == self.records[role]['enabled'], 'recovery not confirmed')
        if 'links' in self.records[role]:
            require(startup_links(self.base/self.names[role])==self.records[role]['links'],
                    'startup links differ after restoration')
