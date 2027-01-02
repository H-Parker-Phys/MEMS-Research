#!/bin/bash
# Read one flight controller log straight from its place on the card, without the card's file index.
# Run on the Pi as root, with the FC in USB-drive mode and the card not mounted. Only reads the card.
#   read_log_raw.sh FIRST_CLUSTER CLUSTERS OUTPUT [SKIP_BYTES]
# Why: the FC's USB link gets about 1 in 100 blocks wrong. A wrong block in the file index makes a normal
# copy repeat part of the log. Betaflight stores each log in one piece, so the index is not needed.
# The first cluster and size come from the card's LOGS directory. The layout below is for our card:
# 32 KiB clusters, data area from sector 29888. Used for garage LOG00012 (26368 3968) and
# LOG00013 (30336 25984, skipping the first 136 MiB, which had copied correctly).
set -euo pipefail
skip=${4:-0}
start=$(( (29888 + ($1 - 2) * 64) * 512 + skip ))
dd if=/dev/sda1 of="$3" bs=64K iflag=direct,skip_bytes,count_bytes skip=$start count=$(( $2 * 32768 - skip ))
