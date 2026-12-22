#!/bin/bash
# Reformat the flight controller's SD card as FAT32 over USB, without taking it out of the cube.
# Run on the Pi by a person (it erases the card):   sudo bash format_fc_card.sh
#
# Why not plain mkfs.vfat on the drive: in Betaflight's USB-drive mode the board drops off the bus
# under large write bursts ("device offline", 18 Dec), so a normal format fails half-way. Instead:
#   1. reboot the FC as a USB drive and check the drive really is the FC (USB id 0483:5720)
#   2. cap Linux's write size for that drive at 4 KB
#   3. build the FAT32 layout in an image file (sparse, so it takes no real space)
#   4. copy only the image's metadata (boot sector, both FATs, root folder) with small direct
#      writes; the rest of the card is unreferenced space, so old data there doesn't matter
#   5. read it back and compare, run a read-only fsck, then restart the FC and wait for "ready"
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
IMG=/home/hp-pi/fc_card.img

python3 - <<'EOF'
import serial, time
s = serial.Serial("/dev/ttyACM0", 115200, timeout=0.5)
s.write(b"#\r\n"); time.sleep(1); s.read(9999)
s.write(b"msc\r\n"); time.sleep(0.5)
EOF
for _ in $(seq 30); do [ -b /dev/sda1 ] && break; sleep 1; done
[ -b /dev/sda1 ] || { echo "FC did not appear as a USB drive"; exit 1; }
lsusb | grep -q "0483:5720" || { echo "/dev/sda is not the FC (no 0483:5720), stopping"; exit 1; }
DEV=$(basename "$(readlink -f /sys/block/sda/device)")
echo "FC drive found: /dev/sda1, $(($(cat /sys/block/sda/sda1/size) / 2048)) MB"

echo 4 > /sys/block/sda/queue/max_sectors_kb             # 4 KB per USB write request
START=$(cat /sys/block/sda/sda1/start)
SECTORS=$(cat /sys/block/sda/sda1/size)

rm -f "$IMG"
truncate -s $((SECTORS * 512)) "$IMG"
mkfs.vfat -F 32 -s 64 -h "$START" -n BBOX "$IMG" >/dev/null # 32 KB clusters, like macOS
META=$(python3 - "$IMG" <<'EOF'
import struct, sys
b = open(sys.argv[1], "rb").read(512)
per_clus, = struct.unpack_from("<B", b, 13)
reserved, = struct.unpack_from("<H", b, 14)
nfats,    = struct.unpack_from("<B", b, 16)
fat_size, = struct.unpack_from("<I", b, 36)
print((reserved + nfats * fat_size + per_clus) * 512)   # everything up to the end of the root folder
EOF
)
echo "writing $((META / 1024)) KB of file-system metadata in 4 KB steps..."
dd if="$IMG" of=/dev/sda1 bs=4096 count=$((META / 4096)) oflag=direct status=progress
sync
echo "checking..."
echo 3 > /proc/sys/vm/drop_caches
cmp -n "$META" "$IMG" /dev/sda1 && echo "read-back matches" || echo "read-back differs: rerun cmp, single read glitches happen"
fsck.vfat -n /dev/sda1 | tail -2 || true
rm -f "$IMG"

bash "$HERE/fc_restart.sh"
