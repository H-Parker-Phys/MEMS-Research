#!/bin/bash
# Copy new experiment data from the Pi to CASE's host. Run hourly by case-sync.timer, not by the
# agent: a day of data takes ~30 min over the garage Wi-Fi, too long for a step in a model's job.
# --append sends only what was added since last time (the files only ever grow). Never deletes.
set -uo pipefail
STATUS=~/data/sync_status.txt
if rsync -a --append --timeout=120 --include='run_202612[23]*/' --include='run_202612[23]*/**' \
     --include='fc_watch.csv' --exclude='*' pi:/home/hp-pi/data/ ~/data/ \
   && rsync -a --ignore-times --timeout=120 --include='run_202612[23]*/' --include='meta.json' \
     --exclude='*' pi:/home/hp-pi/data/ ~/data/; then      # meta.json is rewritten, not appended to
    r=OK
else
    r="FAILED (rsync exit $?)"
fi
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $r" | tee "$STATUS"
[ "$r" = OK ]
