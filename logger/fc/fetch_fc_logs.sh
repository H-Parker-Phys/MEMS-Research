#!/bin/bash
# Copy the flight controller's blackbox logs to the Pi over USB, without opening the cube.
#
# 1. Tell Betaflight to reboot as a USB drive ("msc" CLI command). Logging stops.
# 2. Mount the SD card read-only and copy LOGS/*.BFL to ~/data/fc_logs/<timestamp>/.
# 3. Power-cycle the FC's USB port (hub 1-1, port 2) so it boots normally and starts a new log.
#
# Usage on the Pi:  bash fetch_fc_logs.sh          copy all logs
#                   bash fetch_fc_logs.sh --list   only list the card (sizes, dates), copy nothing
# The card is mounted read-only. Never delete files on it from Linux: an earlier --clear option
# deleted logs and Betaflight's FREESPAC.E, and the card's file system ended up corrupted (18 Dec).
# To free space, reformat the card as FAT32 instead.
set -euo pipefail
HUB=1-1
PORT=2
DEST=~/data/fc_logs/$(date -u +%Y%m%d_%H%M%SZ)
MNT=/mnt/fc
LIST_ONLY=0; [ "${1:-}" = "--list" ] && LIST_ONLY=1

sudo python3 - <<'EOF'
import serial, time
s = serial.Serial("/dev/ttyACM0", 115200, timeout=0.5)
s.write(b"#\r\n"); time.sleep(1); s.read(9999)
s.write(b"msc\r\n"); time.sleep(0.5)
EOF

for _ in $(seq 30); do [ -b /dev/sda1 ] && break; sleep 1; done
[ -b /dev/sda1 ] || { echo "FC did not appear as a USB drive"; exit 1; }

sudo mkdir -p $MNT
sudo mount -o ro,uid=$(id -u) /dev/sda1 $MNT
if [ $LIST_ONLY = 1 ]; then
    ls -la --time-style=+%Y-%m-%dT%H:%M $MNT $MNT/LOGS || true
else
    mkdir -p "$DEST"
    start=$(date +%s)
    cp -v $MNT/LOGS/*.BFL "$DEST"/ || echo "WARNING: no logs found on the card"   # carry on, so the FC still gets restarted
    echo "copied $(du -sh "$DEST" | cut -f1) in $(( $(date +%s) - start )) s to $DEST"
fi

sudo umount $MNT

# Restart the FC and wait for its SD card to report "ready". The USB link coming back is not
# enough: twice on 18 Dec the card failed to start and nothing was logged.
sudo bash "$(cd "$(dirname "$0")" && pwd)/fc_restart.sh"
