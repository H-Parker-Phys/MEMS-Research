#!/bin/bash
# Bring the flight controller back from USB-drive mode and wait until its SD card is ready.
# Run on the Pi as root (called by fetch_fc_logs.sh and format_fc_card.sh).
#
# Step 1 power-cycles the FC's USB port (the only way out of drive mode). On 18 Dec that left the
# SD card in "Startup failed" in 2 of ~4 tries, while leaving the CLI (which restarts the FC in
# software) always brought it up. So: power-cycle, and if the card isn't ready within 30 s,
# restart in software, up to 3 times.
HERE="$(cd "$(dirname "$0")" && pwd)"
uhubctl -l 1-1 -p 2 -a cycle -d 5 >/dev/null
for attempt in 1 2 3 4; do
    for _ in $(seq 6); do
        sleep 5
        state=$(python3 "$HERE/sd_free.py" 2>/dev/null || true)
        case "$state" in state=ready*) echo "FC SD card $state. Logging."; exit 0 ;; esac
    done
    [ "$attempt" = 4 ] && break
    echo "SD card not ready ($state), software restart $attempt"
    python3 - <<'PY'
import serial, time
s = serial.Serial("/dev/ttyACM0", 115200, timeout=0.5)
s.write(b"#\r\n"); time.sleep(1); s.read(9999)
s.write(b"exit\r\n"); time.sleep(0.5)          # leaving the CLI restarts the FC
PY
done
echo "ERROR: FC SD card did not start. The FC is NOT logging."
exit 1
