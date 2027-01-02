"""Convert the logger's hourly CSV files to compact binary files, one per hour and sensor.

  python analysis/to_binary.py data/run_<time> [...]      -> data/fast/<run>/<sensor>_<hour>.npz
Each holds  raw   int16, N x 7: ax ay az gx gy gz temp (sensor counts)
            t     float64, N: read time in seconds since the run started

Repairing shifted MPU-6050 data (part 1 of the garage run)
  The MPU-6050 sends 14 bytes per sample: ax ay az temp gx gy gz, two bytes each. Its 1024-byte buffer
  is not a whole number of samples, so each time it overflowed, everything after it was read out of
  step: usually by whole words, sometimes by an odd number of bytes. Little was lost except around the
  overflow itself. An overflow always leaves a pause in the read times, so each stretch between pauses is
  joined back into one stream of bytes and tried at all 14 positions. The right one is obvious: the
  cube never moved, so az, gx and gy must sit near their known resting values. Rows that still do not
  fit (a few around each overflow) are dropped and counted.
"""
import glob
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

FIFO_ORDER = [0, 1, 2, 6, 3, 4, 5]       # CSV columns (ax ay az gx gy gz temp) in FIFO order
REST = {2: 12900, 4: 575, 5: -310}       # resting counts of az, gx, gy by position in the FIFO
WITHIN = {2: 700, 4: 150, 5: 150}        # many times the noise, and wide enough for the drift
PAUSE_S = 0.3                            # the buffer takes 0.37 s to fill


def plausible(words):
    return np.all([np.abs(words[:, k].astype(int) - REST[k]) < WITHIN[k] for k in REST], axis=0)


def realign(raw, t):
    """Return (raw, t, rows that were shifted) with every MPU-6050 row back in step."""
    words = raw[:, FIFO_ORDER]
    good = plausible(words)
    if good.all():
        return raw, t, 0
    out_w, out_t, shifted = [], [], 0
    cuts = np.flatnonzero(np.diff(t) > PAUSE_S) + 1
    for a, b in zip(np.r_[0, cuts], np.r_[cuts, len(t)]):
        stream = words[a:b].astype(">i2").tobytes()
        best = None
        for k in range(14):
            n = (len(stream) - k) // 14
            w = np.frombuffer(stream, ">i2", n * 7, k).reshape(n, 7)
            ok = plausible(w)
            if best is None or ok.sum() > best[2].sum():
                best = k, w, ok
        k, w, ok = best
        shifted += len(w) if k else 0
        out_w.append(w[ok])
        out_t.append(t[a:a + len(w)][ok])
    w = np.vstack(out_w)
    fixed = np.empty(w.shape, np.int16)
    fixed[:, FIFO_ORDER] = w
    return fixed, np.concatenate(out_t), shifted


def convert(path):
    run, name = os.path.basename(os.path.dirname(path)), os.path.basename(path)[:-4]
    with open(path, "rb") as f:
        text = f.read()
    # A power cut can leave a partial last row and blank bytes, so keep only complete rows.
    lines = [r for r in text.split(b"\n")[1:] if r.count(b",") == 8 and b"\0" not in r]
    x = np.loadtxt(lines, delimiter=",", usecols=range(1, 9))
    t, raw = x[:, 0], x[:, 1:].astype(np.int16)
    n_in, shifted = len(raw), 0
    if name.startswith("mpu6050"):
        raw, t, shifted = realign(raw, t)
    out = os.path.join("data/fast", run)
    os.makedirs(out, exist_ok=True)
    np.savez(os.path.join(out, name + ".npz"), raw=raw, t=t)
    return run, name, n_in, len(raw), shifted, np.median(raw, axis=0).astype(int).tolist()


if __name__ == "__main__":
    files = sorted(f for r in sys.argv[1:] for f in glob.glob(os.path.join(r, "*_[0-9][0-9][0-9].csv")))
    with ProcessPoolExecutor(6) as pool:
        for r in pool.map(convert, files):
            print(*r, flush=True)
