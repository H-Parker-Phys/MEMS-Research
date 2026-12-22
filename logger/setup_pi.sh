#!/bin/bash
# One-off Pi setup for the IMU logger. Run once on the Pi:  sudo bash setup_pi.sh
# - I2C bus 1 (pins 3/5) for the LSM6DSOX
# - software I2C bus 3 on GPIO 23/24 (pins 16/18) for the GY-521
# - i2c-tools, smbus2, numpy
# Safe to re-run: each line is only added once. Reboot afterwards.
set -euo pipefail
F=/boot/firmware/config.txt
cp "$F" "$F.bak-$(date +%Y%m%d-%H%M%S)"

add_line() { grep -qxF "$1" "$F" || echo "$1" >> "$F"; }
# Append under an [all] section so a [pi5]-style filter above can't swallow our lines.
grep -qxF "# --- Photonic-Mems IMU logger ---" "$F" || printf "\n[all]\n# --- Photonic-Mems IMU logger ---\n" >> "$F"
add_line "dtparam=i2c_arm=on"
add_line "dtoverlay=i2c-gpio,bus=3,i2c_gpio_sda=23,i2c_gpio_scl=24"

grep -qxF "i2c-dev" /etc/modules || echo "i2c-dev" >> /etc/modules

apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq i2c-tools python3-smbus2 python3-numpy

usermod -aG i2c "${SUDO_USER:-hp-pi}"

echo
echo "Done. Tail of $F:"
tail -5 "$F"
echo
echo "Now reboot:  sudo reboot"
