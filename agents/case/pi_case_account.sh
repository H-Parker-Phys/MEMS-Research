#!/bin/bash
# Run once on the Pi with sudo. Creates the "case" account CASE logs in as, with:
#   - read-only access to the experiment data (~hp-pi/data) and code (~hp-pi/photonic-mems)
#   - sudo for exactly: restarting/checking imu-logger, reading its journal, the FC fetch script
#     (Tier 2 in CASE's rules: it asks Harrison first) and the FC state query
# Nothing else: no general sudo, no write access to data.
# Usage: sudo bash pi_case_account.sh "<CASE's public key line>"
set -euo pipefail
KEY="$1"
id case >/dev/null 2>&1 || useradd -m -s /bin/bash case
install -d -m 700 -o case -g case /home/case/.ssh
echo "$KEY" > /home/case/.ssh/authorized_keys
chown case:case /home/case/.ssh/authorized_keys; chmod 600 /home/case/.ssh/authorized_keys

apt-get install -y -qq acl >/dev/null
setfacl -m u:case:x /home/hp-pi                                   # pass through, no listing
for d in /home/hp-pi/data /home/hp-pi/photonic-mems; do
    setfacl -R -m u:case:rX "$d"                                  # read existing files
    setfacl -R -d -m u:case:rX "$d"                               # and new ones
done

cat > /etc/sudoers.d/case <<'EOF'
case ALL=(root) NOPASSWD: /usr/bin/systemctl restart imu-logger, /usr/bin/systemctl status imu-logger, /usr/bin/journalctl -u imu-logger *, /usr/bin/journalctl -u fc-watch *, /usr/bin/python3 /home/hp-pi/photonic-mems/logger/fc/sd_free.py
case ALL=(hp-pi) NOPASSWD: /bin/bash /home/hp-pi/photonic-mems/logger/fc/fetch_fc_logs.sh
EOF
chmod 440 /etc/sudoers.d/case
visudo -cf /etc/sudoers.d/case
echo "case account ready"
