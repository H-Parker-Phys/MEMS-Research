"""Noise and drift of the three IMUs from the 12-day garage run.

  python analysis/noise.py            reads data/fast/, writes results/noise_garage.json

Two passes over each breakout sensor, because no single one covers 5 ms to 4 days:
  short  tau up to 30 s: sample by sample within each hourly file, averaged over all hours
  long   tau from 1 s:   1 s means placed on a clock covering all 12 days, NaN where data is missing
Where they overlap (1-30 s) they must agree; that is a check on both.
The flight controller's logs have a real time for every sample, so each log goes on its own 248.3 Hz clock.

"detrended" removes a straight-line dependence on the sensor's own temperature from the 1 s means.
"""
import glob
import json
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from allan import adev

RUNS = ["run_20261220_231801Z", "run_20261223_120342Z", "run_20261230_225857Z"]
CAL = {"lsm6dsox": "results/calibration_run_20261218_163507Z.json",
       "mpu6050": "results/calibration_run_20261218_163507Z.json",
       "icm20602": "results/calibration_fc_20261218_210111Z_LOG00002.json"}
RATE = {"lsm6dsox": 212.4, "mpu6050": 200.05}
GYRO = {"lsm6dsox": 0.00875, "mpu6050": 1 / 131, "icm20602": 1 / 16.4}       # deg/s per count
FC_RATE = 248.308        # samples/s by the FC's own clock; one value for every log so their averaging times match
SETTLE_S = 2             # the LSM6DSOX gyro reads wildly for its first second after power-up
SHORT = np.geomspace(0.005, 30, 40)
LONG = np.geomspace(1, 4e5, 56)
CH = ["ax", "ay", "az", "gx", "gy", "gz"]


def scales(name):
    """counts -> ug (accelerometer, calibrated) and mdps (gyro, nominal)."""
    ax = json.load(open(CAL[name]))["sensors"][name]["axes"]
    return np.array([1e6 / ax[k]["scale_counts_per_g"] for k in "xyz"] + [GYRO[name] * 1e3] * 3)


def hour(path):
    """One hourly file: short-tau variances, and means of each second (by read time)."""
    d = np.load(path)
    name = os.path.basename(path).split("_")[0]
    awake = d["t"] > SETTLE_S
    raw, t = d["raw"][awake].astype(float), d["t"][awake]
    y = raw[:, :6] * scales(name)
    tau, s, pairs = adev(y, RATE[name], SHORT)
    sec = np.floor(t).astype(int)
    first = sec[0]
    n = np.bincount(sec - first)
    means = np.column_stack([np.bincount(sec - first, w) for w in np.column_stack([y, raw[:, 6]]).T])
    with np.errstate(invalid="ignore", divide="ignore"):
        means = means / n[:, None]
    means[n < 0.5 * RATE[name]] = np.nan
    return tau, s ** 2, first, means


def combine(parts):
    """Average variances from many stretches, weighting by the number of window pairs."""
    v, w = {}, {}
    for tau, var, pairs in parts:
        for a, b, c in zip(tau, var, pairs):
            k = round(float(a), 6)
            v[k] = v.get(k, 0) + b * c
            w[k] = w.get(k, 0) + c
    ks = sorted(v)
    return np.array(ks), np.array([np.sqrt(v[k] / w[k]) for k in ks]), np.array([w[k] for k in ks])


def breakout(name, pool):
    from datetime import datetime
    start = [datetime.fromisoformat(json.load(open(f"data/{r}/meta.json"))["start_utc"]).timestamp() for r in RUNS]
    short, clock = [], np.full((int(12.1 * 86400), 7), np.nan)
    for r, s0 in zip(RUNS, start):
        for tau, var, first, means in pool.map(hour, sorted(glob.glob(f"data/fast/{r}/{name}_*.npz"))):
            short.append((tau, var, np.ones(len(tau))))
            i = int(round(s0 - start[0])) + first
            clock[i:i + len(means)] = means
    clock = clock[:np.flatnonzero(np.isfinite(clock[:, 0]))[-1] + 1]
    temp = clock[:, 6] / (256 if name == "lsm6dsox" else 340) + (25 if name == "lsm6dsox" else 36.53)
    ok = np.isfinite(clock).all(axis=1)
    flat, slope = clock[:, :6].copy(), []
    for c in range(6):
        b, a = np.polyfit(temp[ok], clock[ok, c], 1)
        flat[:, c] -= a + b * temp
        slope.append(b)
    np.savez(f"data/fast/{name}_seconds.npz", clock=clock[:, :6], temp=temp)
    ts, ss, ps = combine(short)
    return dict(short=(ts, ss, ps), long=adev(clock[:, :6], 1, LONG), detrended=adev(flat, 1, LONG),
                temp_c=(float(np.nanmin(temp)), float(np.nanmax(temp))), per_degC=slope,
                days=ok.sum() / 86400, missing=1 - ok.mean())


def fc_log(path):
    """One flight controller log on its own sample clock. Each log is a separate stretch: the FC has no
    date, so the time between logs is unknown."""
    d = np.load(path)
    k, step = d["k"] - d["k"][0], float(d["step_s"])
    awake = k * step > SETTLE_S
    y = np.full((k[-1] + 1, 6), np.nan)
    y[k[awake]] = d["raw"][awake] * scales("icm20602")
    tau, sig, pairs = adev(y, FC_RATE, np.geomspace(0.004, 4e5, 70), 0.8)
    return (tau, sig ** 2, pairs), len(k) * step / 86400


def main():
    out = {}
    with ProcessPoolExecutor(5) as pool:
        for name in ("lsm6dsox", "mpu6050"):
            out[name] = breakout(name, pool)
    with ProcessPoolExecutor(2) as pool:
        logs = list(pool.map(fc_log, sorted(glob.glob("data/fast/fc_garage/LOG*.npz"))))
    out["icm20602"] = dict(long=combine([l[0] for l in logs]), days=sum(l[1] for l in logs))

    def plain(o):
        if isinstance(o, dict):
            return {k: plain(v) for k, v in o.items()}
        if isinstance(o, (tuple, list)):
            return [plain(v) for v in o]
        return o.tolist() if isinstance(o, (np.ndarray, np.generic)) else o
    json.dump(plain({"units": "accelerometer ug, gyro mdps", "channels": CH, **out}), open("results/noise_garage.json", "w"))

    for name, r in out.items():
        print(f"\n{name}: {r['days']:.2f} days")
        if "short" in r:
            a, b = r["short"], r["long"]
            for tau in (2, 10, 25):
                i, j = np.argmin(abs(a[0] - tau)), np.argmin(abs(b[0] - tau))
                print(f"  overlap near {tau:2d} s: short/long, scaled to equal tau", (a[1][i] * np.sqrt(a[0][i]) / (b[1][j] * np.sqrt(b[0][j]))).round(3))
            print("  temperature", np.round(r["temp_c"], 1), "C; change per C", np.round(r["per_degC"], 1), f"; missing {r['missing']:.3%}")
        for key in ("short", "long", "detrended"):
            if key in r:
                print(" ", key)
                for tau, s, p in list(zip(*r[key]))[::4]:
                    print(f"   {tau:10.3f} s  " + " ".join(f"{v:9.3f}" for v in s) + f"   pairs {p:.0f}")


if __name__ == "__main__":
    main()
