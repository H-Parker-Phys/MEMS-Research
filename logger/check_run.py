"""Quick sanity check of a logger run: rates, gaps, gravity, gyro offsets, temperature.

Usage:  python3 check_run.py [run_dir] [--last N]
        run_dir  default: newest ~/data/run_*
        --last N only the newest N hourly files per sensor (25 = about the last day)

Reads one hourly file at a time, so memory use doesn't grow with the length of the run. (The first
version loaded the whole run and was killed for using 1.9 GB on CASE's 2 GB machine, 25-27 Dec.)

What "healthy" looks like for a cube sitting still:
  rate      steady, within a few % of nominal
  gaps      few; each one longer than GAP_S means samples were lost (a FIFO overflow)
  |a|       close to 1 g (factory offsets allow a large error on the MPU-6050 before calibration)
  gyro std  small (~0.03-0.1 °/s); a large value means the cube moved
  columns   every 1000-sample block inside RANGE. A shifted FIFO frame puts another sensor's
            value in each column, which shows up as an impossible temperature or |a|.
"""
import argparse
import glob
import json
import os

import numpy as np

GAP_S = 0.3
BLOCK = 1000
RANGE = {"|a| (g)": (0.7, 1.3), "temperature (°C)": (-10, 50), "gyro (°/s)": (-20, 20)}

ap = argparse.ArgumentParser()
ap.add_argument("run", nargs="?")
ap.add_argument("--last", type=int, default=0)
args = ap.parse_args()
run = args.run or sorted(glob.glob(os.path.expanduser("~/data/run_*")))[-1]
meta = json.load(open(os.path.join(run, "meta.json")))
print(run)

for name, s in meta["sensors"].items():
    files = sorted(glob.glob(os.path.join(run, f"{name}_*.csv")))[-args.last:]
    acc, gyr, noise_a, noise_g, temps, bad = [], [], [], [], [], []
    n_gaps, longest, prev_t, first, last = 0, 0.0, None, None, None
    for f in files:
        with open(f, "rb") as fh:                         # a file still growing can end mid-line,
            rows = sum(line.endswith(b"\n") for line in fh) - 1      # so read complete lines only
        if rows < BLOCK:
            continue
        x = np.loadtxt(f, delimiter=",", skiprows=1, max_rows=rows, ndmin=2)
        x = x[x[:, 1] > 1.0]                              # skip start-up settling
        if len(x) < BLOCK:
            continue
        t = np.unique(x[:, 1])
        gaps = np.diff(t if prev_t is None else np.r_[prev_t, t])
        n_gaps, longest, prev_t = n_gaps + int((gaps > GAP_S).sum()), max(longest, gaps.max()), t[-1]
        first = first or (x[0, 0], x[0, 1])
        last = (x[-1, 0], x[-1, 1])

        b = x[: len(x) // BLOCK * BLOCK].reshape(-1, BLOCK, x.shape[1])
        a = b[:, :, 2:5] * s["acc_g_per_count"]
        g = b[:, :, 5:8] * s["gyro_dps_per_count"]
        temp = eval(s["temp_c"], {"counts": b[:, :, 8]})
        block = {"|a| (g)": np.linalg.norm(a.mean(1), axis=1), "temperature (°C)": temp.mean(1),
                 "gyro (°/s)": g.mean(1)}
        for what, v in block.items():
            lo, hi = RANGE[what]
            if v.min() < lo or v.max() > hi:
                bad.append(f"{os.path.basename(f)}: {what} {v.min():.2f} to {v.max():.2f}")
        acc.append(a.mean((0, 1)))
        gyr.append(g.mean((0, 1)))
        noise_a.append(np.median(a.std(1), axis=0))       # median over blocks: ignores knocks
        noise_g.append(np.median(g.std(1), axis=0))
        temps += [temp.mean(1).min(), temp.mean(1).max()]
    if not acc:
        print(f"\n{name}: not enough data yet")
        continue
    rate = (last[0] - first[0]) / (last[1] - first[1])
    mean_a = np.mean(acc, axis=0)
    print(f"\n{name}: {len(files)} files, {(last[1] - first[1]) / 3600:.1f} h")
    print(f"  rate     {rate:.2f}/s (nominal {s['nominal_rate_hz']:.0f}); {n_gaps} gaps over "
          f"{GAP_S} s, longest {longest:.2f} s")
    print(f"  accel    mean {np.round(mean_a, 4)} g, |a| = {np.linalg.norm(mean_a):.4f} g, "
          f"noise {np.round(np.mean(noise_a, axis=0) * 1e3, 2)} mg")
    print(f"  gyro     mean {np.round(np.mean(gyr, axis=0), 3)} °/s, "
          f"noise {np.round(np.mean(noise_g, axis=0), 3)} °/s")
    print(f"  temp     {min(temps):.2f} to {max(temps):.2f} °C")
    print("  columns  " + ("PASS" if not bad else f"FAIL in {len(bad)} places: " + "; ".join(bad[:4])))
print("\noverruns (FIFO overflow events):", meta.get("overruns", "run still going"))
