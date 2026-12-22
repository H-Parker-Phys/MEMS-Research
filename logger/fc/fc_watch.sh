#!/bin/bash
# FC logging watchdog, run every 10 min as root by fc-watch.timer.
#
# Records the FC's SD-card state and free space in ~/data/fc_watch.csv. The free space shrinks
# while Betaflight is logging, so a flat value means the log has stopped. In that case, or if the
# card isn't ready, it restarts the FC with fc_restart.sh.
# Why: from 18 to 20 Dec the FC logged only ~7.5 h out of ~24 h of breakout runs. Its log stopped
# partway through each run and nobody noticed.
#
# Free space is reported in 4 MB steps. At 250 Hz the log grows ~0.4 MB/min, so 30 min with no
# change (3 checks) means it has stopped.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
CSV=/home/hp-pi/data/fc_watch.csv
STALL_CHECKS=3

now=$(date -u +%Y-%m-%dT%H:%M:%SZ)
[ -f "$CSV" ] || { echo "time_utc,state,free_mb,action" > "$CSV"; chown hp-pi: "$CSV"; }

# Leave the FC alone while a log fetch or restart is running (it is then a USB drive, or booting).
if pgrep -f "fetch_fc_logs.sh|fc_restart.sh|format_fc_card.sh" >/dev/null || lsusb -d 0483:5720 >/dev/null; then
    echo "$now,,,skipped_busy" >> "$CSV"; exit 0
fi

out=$(python3 "$HERE/sd_free.py" 2>/dev/null)
state=$(sed -n 's/^state=\([a-z ]*\) error.*/\1/p' <<<"$out")
free=$(sed -n 's/.* free=\([0-9.]*\) MB.*/\1/p' <<<"$out")

action=ok
if [ "$state" != "ready" ]; then
    action=restart_not_ready
elif [ "${free%.*}" -lt 50 ]; then
    action=card_full                         # nothing a restart can fix
else
    # Stalled if the last STALL_CHECKS rows were all "ok" with this same free value.
    same=$(tail -n "$STALL_CHECKS" "$CSV" | awk -F, -v f="$free" '$2=="ready" && $3==f && $4=="ok"' | wc -l)
    [ "$same" -ge "$STALL_CHECKS" ] && action=restart_stalled
fi
echo "$now,$state,$free,$action" >> "$CSV"

if [ "${action#restart}" != "$action" ]; then
    result=$(bash "$HERE/fc_restart.sh" 2>&1 | tail -1)
    echo "$(date -u +%Y-%m-%dT%H:%M:%SZ),,,restart_result: ${result//,/;}" >> "$CSV"
fi
