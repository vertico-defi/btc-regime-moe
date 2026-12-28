# Synthetic ownership-lock investigation

The legacy journal implementation takes an exclusive nonblocking `flock` on
its writer lock, and the user service is configured to restart on failure.
This fixture rehearses the same cooperative locking semantics on synthetic
files only. Tests exercise cross-process exclusion, normal and abrupt holder
exit, and detection of a changed path identity.

This does not acquire or change the legacy lock. An advisory lock only excludes
cooperating writers of the same inode; path replacement, another state path,
the stop-to-acquire race, launcher identity and crash recovery still require
an independently verified real handover design. The fixture cannot authorize
retirement or establish exclusive production ownership.
