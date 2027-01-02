"""Compare allan.py with the allantools library on real garage data.

  python analysis/check_allan.py      (needs: pip install allantools, data/fast/ and noise.py run once)

allantools cannot handle gaps, so this uses stretches without any.
"""
import glob

import allantools
import numpy as np

from allan import adev

seconds = np.load("data/fast/lsm6dsox_seconds.npz")["clock"]
ok = np.isfinite(seconds).all(axis=1)
edges = np.flatnonzero(np.diff(np.r_[0, ok, 0]))
start, end = edges[::2], edges[1::2]
i = np.argmax(end - start)
mpu = np.load(sorted(glob.glob("data/fast/run_20261223_120342Z/mpu6050_*.npz"))[50])["raw"]

CASES = [("LSM6DSOX az, 1 s means", seconds[start[i]:end[i], 2], [1, 10, 100, 1000]),
         ("LSM6DSOX gx, 1 s means", seconds[start[i]:end[i], 3], [1, 10, 100, 1000]),
         ("MPU-6050 ax, every sample", mpu[2000:402000, 0].astype(float), [1, 8, 64, 512, 4096])]
for name, y, m in CASES:
    taus = np.array(m, float)
    mine = adev(y[:, None], 1, taus)[1][:, 0]
    ref = allantools.oadev(y, rate=1, data_type="freq", taus=taus)[1]
    worst = abs(mine / ref - 1).max()
    print(f"{name}: {len(y)} points, worst difference {worst:.1e}", "PASS" if worst < 1e-6 else "FAIL")
