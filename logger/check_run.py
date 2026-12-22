"""Quick sanity check of a logger run: rates, gaps, gravity, gyro offsets, temperature.

Usage on the Pi:  python3 check_run.py [run_dir]      (default: newest ~/data/run_*)

What "healthy" looks like for a cube sitting still:
  rate      steady, within a few % of nominal; no gaps (gaps mean samples were lost)
  |a|       close to 1 g (factory offsets allow a few % error before calibration)
  gyro std  small (~0.05-0.1 °/s); a large value means the cube moved
"""
import glob
import json
import os
import sys

import numpy as np

run = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob(os.path.expanduser("~/data/run_*")))[-1]
meta = json.load(open(os.path.join(run, "meta.json")))
print(run)
for name, s in meta["sensors"].items():
    x = np.vstack([np.loadtxt(f, delimiter=",", skiprows=1, ndmin=2)
                   for f in sorted(glob.glob(os.path.join(run, f"{name}_*.csv")))])
    x = x[x[:, 1] > 1.0]                                  # skip the first second (start-up settling)
    n, t = x[:, 0], x[:, 1]
    rate = np.polyfit(t, n, 1)[0]                         # samples per second of Pi clock
    batch_t = np.unique(t)
    gaps = np.diff(batch_t)
    a = x[:, 2:5] * s["acc_g_per_count"]
    g = x[:, 5:8] * s["gyro_dps_per_count"]
    temp_c = eval(s["temp_c"], {"counts": x[:, 8]})
    print(f"\n{name}: {len(x)} samples over {t[-1] - t[0]:.0f} s")
    print(f"  rate     {rate:.2f}/s (nominal {s['nominal_rate_hz']:.0f}); longest gap between reads "
          f"{gaps.max() * 1e3:.0f} ms")
    print(f"  accel    mean {np.round(a.mean(0), 4)} g, |a| = {np.linalg.norm(a.mean(0)):.4f} g, "
          f"std {np.round(a.std(0) * 1e3, 2)} mg")
    print(f"  gyro     mean {np.round(g.mean(0), 3)} °/s, std {np.round(g.std(0), 3)} °/s")
    print(f"  temp     {temp_c.min():.2f} to {temp_c.max():.2f} °C")
print("\noverruns (FIFO overflow events):", meta.get("overruns", "run still going"))
