#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$(readlink -f "$0")")"
exec 8>supervisor.lock
flock -n 8 || exit 75
for n in 1 2 3; do
 echo "$(date -u +%FT%TZ) SUPERVISOR attempt=$n" >>logs/production.log
 ./run_production.sh
 result=$?
 if [[ $result -eq 0 ]]; then exit 0; fi
 echo "$(date -u +%FT%TZ) SUPERVISOR exit=$result attempt=$n" >>logs/production.log
 [[ $result -eq 75 ]] && exit 75
 sleep $((30*n))
done
exit 1
