# Proposed operational amendment: historical inspection

Status: **pending explicit acceptance**. The protocol required a working
inspection launcher to be tested before design freeze. The original standalone
launcher was only tested after the freeze and fails in Python isolated mode;
this timing cannot be changed retrospectively. No scientific requirement or
result is changed by the proposed operational deviation.

The original design SHA-256 is
`d38fd35d64f9e1beaf01cb034f46d9623a766306d51098bb3b2966f9525a6e06`.
The frozen launcher (`c8055fdfce01fea85f6643bbe2997b60bfe127cc82f3f544f1eb15a3263fad65`)
and inspector (`11d6a5fb6a2bfa462c8ab5ea12d6a7d6d2fb1e56b4d133387832a401ac7704c8`)
remain unchanged. The launcher fails because Python `-I` omits the script
directory from `sys.path`, preventing `annual_lock5b` from being imported.

The proposed separate supported command is `bash
amendments/diagnostic_v1/inspect.sh` with the original inspector arguments.
Its wrapper adds the authenticated frozen source directory and calls the
unchanged inspector as a child of the same host-visible guard, with the same
singleton lock, low priority, cutoff and safety checks. Its components are:

* `inspect.sh`: SHA-256 `34c46e201e4cf594966fa725f17d5fec5db1af012c8f5cadedd5e64f8b3cec70`.
* `inspect_guarded.py`: SHA-256 `5602d1789aa68f582531e9f78f0103096ead25c1bad8e00790aaca6be708d4a6`.
* `inspect_worker.py`: SHA-256 `9031778f0c5ec46530e6b666ef613fd2ad70e5404f27948aa9a5fe2b180317de`.

The production inspection evidence SHA-256 is
`b86b565dfd92603f3b8527dfd9ffb3348b8402707a3e30ec5693a76d76d3658e`;
the filter test evidence SHA-256 is
`a7062d3651c366d13ed0050a1b4d95f341f9a518e98b4e11d5f63996501c23b4`.
The separate launcher returned a real entry and independently matched saved
forecast and account arrays. Exact timestamp, abstention and blocked filters
each returned and checked one row; a reserved timestamp was rejected before
market access. Individual rows remain private. All scientific artifacts,
original receipts, sources and published history remain intact. No training,
forecast generation or trading simulation was repeated for this proposal.
