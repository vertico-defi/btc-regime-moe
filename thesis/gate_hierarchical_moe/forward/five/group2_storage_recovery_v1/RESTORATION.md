# Group 2 recovery and restoration

On 31 December 2026 the authorized sequential operation removed all 36 allowlisted monthly trade caches. It released 7,857,254,400 allocated bytes. Filesystem availability rose from 33,686,728,704 to 41,539,035,136 bytes during removal, a measured net gain of 7,852,306,432 bytes. Concurrent filesystem activity accounts for differences between the two measures. No other pre-existing file was removed. All 1,095 named pre-2026 daily arrays, the original source archives, labels, parser, receipts and trading journals remain local.

Each cache matched its prior candidate, native file identity, current content and historical SHA-256. Each gzip source matched two independently retained references. The restoration procedure verified every calendar day, structured little-endian dtype, array shape, header, record count and byte count. It concatenated the exact daily payloads and compared the materialized result byte for byte with the monthly file. A bounded compressed image additionally proved the largest month before enough space was available for a full raw working copy. A second full raw restore and byte comparison ran immediately before every removal, smallest month first.

The operation held the original workflow lock, checked direct and adjacent-month label dependencies, inspected active consumers, took a kernel write lease on the original inode, rechecked retained file identities and synced the unlink receipts. The operator supplied read-only working-directory evidence for four protected processes. The verification bound those observations to their boot, executable, PID and start ticks. Production heartbeats, pressure, swap and storage safeguards remained enabled. The compact audit receipts, original paths, source identities and process observations are private.

## Restore one selected month

Run the retained procedure from its private integration installation. Use one of the 36 exact authorized months and a new private destination on the same filesystem with room for one full cache above the reserve, operating requirement and separate work allowance. The command creates a new file exclusively and verifies the final byte count and hash. Supply the verified file to the legacy workflow only under a separate, controlled operation. The old label preparation can consume both the selected month and its neighbor.

```sh
cd ~/TradingUni
g=$PWD/integration/five_handover_5a6108d1/group2_recovery_20261231
dest=$(mktemp -d "$g/private/restore-XXXXXXXX")
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
nice -n19 ionice -c3 experiments/macrohft_benchmark/.venv311/bin/python -IB "$g/group2.py" restore --month 202307 --destination "$dest"
```

The removal receipts record each per-day payload hash and the historical whole-file digest. After an interrupted restoration, preserve the partial preview separately and choose a new empty destination for another attempt. The original unrestricted preparation program is unnecessary.

After all removals, the documented restoration command recreated the smallest monthly cache, 71,969,040 bytes, in a fresh temporary preview. A separate readback matched the original SHA-256 with the former cache path still absent. The preview was released after verification.
