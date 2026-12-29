#!/bin/bash
# Monitor script for CASE's hourly health check (hermes cron --monitor-script).
# Prints the experiment's state in a fixed form with no timestamps: if nothing changed since the
# last run, the output is byte-identical and Hermes skips the model call. Any change (logger down,
# FC restarted, more FIFO overruns, rate off, Pi unreachable) wakes CASE with the diff.
raw=$(ssh -o ConnectTimeout=20 -o BatchMode=yes pi '
  echo "logger=$(systemctl is-active imu-logger)"
  echo "fc_watch_timer=$(systemctl is-active fc-watch.timer)"
  echo "status_line=$(sudo -n journalctl -u imu-logger -n 1 -o cat)"
  echo "fc_restarts=$(grep -c restart_result ~hp-pi/data/fc_watch.csv)"
  echo "fc_last=$(tail -1 ~hp-pi/data/fc_watch.csv | cut -d, -f2,4)"
  echo "fc_card_full=$(tail -1 ~hp-pi/data/fc_watch.csv | grep -q card_full && echo yes || echo no)"
  echo "disk_used_pct=$(df --output=pcent / | tail -1 | tr -dc 0-9)"
  echo "run=$(ls -d ~hp-pi/data/run_* | tail -1 | xargs basename)"
' 2>&1) || { echo "pi=UNREACHABLE"; exit 0; }

python3 - "$raw" <<'EOF'
import re, sys
kv = dict(l.split("=", 1) for l in sys.argv[1].splitlines() if "=" in l)
s = kv.pop("status_line", "")
print("pi=reachable")
for k in ("run", "logger", "fc_watch_timer", "fc_restarts", "fc_last", "fc_card_full"):
    print(f"{k}={kv.get(k, '?')}")
print(f"disk_used_pct_band={int(kv.get('disk_used_pct', 0)) // 10 * 10}")
# "t=...s lsm6dsox: n=... (212.4/s) overruns=19 mpu6050: n=... (200.1/s) overruns=73"
for name, nominal in (("lsm6dsox", 212.4), ("mpu6050", 200.2)):
    m = re.search(name + r": n=\d+ \(([\d.]+)/s\) overruns=(\d+)", s)
    if not m:
        print(f"{name}=NO_STATUS_LINE")
        continue
    rate, over = float(m.group(1)), int(m.group(2))
    ok = abs(rate / nominal - 1) < 0.01
    # overruns creep up during a run; report them in steps of 50 so routine growth stays quiet
    print(f"{name}_rate={'ok' if ok else f'OFF ({rate}/s, expected {nominal})'} overruns_band={over // 50 * 50}")
EOF
