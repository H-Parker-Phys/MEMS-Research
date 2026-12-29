#!/bin/bash
# Creates CASE's two scheduled jobs. Run once on CASE's host as the case user, from this folder:
#   bash install_cron.sh
# Refuses to run if the jobs already exist, so running it twice can't duplicate them.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
if hermes cron list 2>&1 | grep -qE "experiment-health|morning-report"; then
    echo "jobs already exist:"; hermes cron list; exit 1
fi
install -m 700 "$HERE/pi_health.sh" ~/.hermes/scripts/pi_health.sh

# Hourly: the monitor script runs every hour; the model is only called when its output changes.
hermes cron create "every 1h" --name "experiment-health" --monitor-script pi_health.sh \
  --workdir /home/case --deliver bot-chat --catch-up off \
  "Hourly health check of the MEMS experiment. The monitor output changed since the last check. \
Act under your rules (AGENTS.md): if imu-logger is not active, restart it (Tier 1) and confirm it \
is running; if the Pi is unreachable, wait 5 minutes and check once more before alerting. Then \
reply in at most 2 sentences: what changed, and what you did or propose. If the change is harmless \
(the FC watchdog recovered by itself, overruns moved up one band), say so in one line."

# Every morning at 07:30 London time.
hermes cron create "30 7 * * *" --timezone Europe/London --name "morning-report" \
  --workdir /home/case --deliver bot-chat \
  "$(cat "$HERE/morning_report.txt")"

hermes cron list
