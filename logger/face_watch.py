"""Live helper for the six-face tilt calibration. Run it in a terminal while turning the cube.

  ssh -t pi python3 ~/photonic-mems/logger/face_watch.py

Once a second it reads the newest LSM6DSOX samples that imu_logger.py wrote, and shows which
sensor axis points down and how long the cube has been still. Once a face has been still for
HOLD_S seconds it is ticked off. The calibration itself is worked out afterwards from the logged
data. This script only tells you when to move on.
"""
import glob
import os
import time

import numpy as np

HOLD_S = 120               # seconds of stillness wanted per face
STILL_DPS = 0.5            # gyro spread below this (°/s) counts as still
WINDOW = 208               # ~1 s of LSM6DSOX samples
G_PER_COUNT = 0.061e-3
DPS_PER_COUNT = 8.75e-3
AXES = ["+x", "-x", "+y", "-y", "+z", "-z"]


def latest_rows(path, n):
    """Last n data rows of a CSV, read from the end of the file."""
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        f.seek(max(0, f.tell() - 60 * (n + 2)))
        lines = f.read().decode().splitlines()[1:]          # first line may be partial
    rows = [list(map(float, ln.split(","))) for ln in lines if ln and ln[0].isdigit()]
    return np.array(rows[-n:])


def main():
    done = {}                                               # axis -> seconds held
    still_since, last_axis = None, None
    while True:
        run = sorted(glob.glob(os.path.expanduser("~/data/run_*")))[-1]
        path = sorted(glob.glob(os.path.join(run, "lsm6dsox_*.csv")))[-1]
        x = latest_rows(path, WINDOW)
        a = x[:, 2:5].mean(0) * G_PER_COUNT
        g_spread = (x[:, 5:8] * DPS_PER_COUNT).std(0).max()
        k = int(np.argmax(np.abs(a)))
        axis = ("+" if a[k] < 0 else "-") + "xyz"[k]        # the sensor axis pointing DOWN
        still = g_spread < STILL_DPS and abs(np.linalg.norm(a) - 1) < 0.1
        now = time.time()
        if not still:
            still_since = None
        elif axis != last_axis or still_since is None:   # just settled, or turned to a new face
            still_since = now
        last_axis = axis
        held = now - still_since if still_since else 0
        if held >= HOLD_S:
            done[axis] = max(done.get(axis, 0), held)
        ticks = " ".join(ax if ax in done else "  " for ax in AXES)      # short: fits 60 columns
        state = f"still {held:3.0f}/{HOLD_S}s" if still else "MOVING      "
        print(f"\rdown {axis} | {state} | done {len(done)}/6: {ticks} ", end="", flush=True)
        if len(done) == 6:
            print("\nAll six faces done. Leave it still and tell Claude.")
            return
        time.sleep(1)


if __name__ == "__main__":
    main()
