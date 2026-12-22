"""Six-face tilt calibration of the accelerometers, from a logger run.

The cube is set on each of its six faces in turn and left still. On each face one sensor axis
points straight down, so the true acceleration reading is +1 g or -1 g on that axis and 0 on the
other two (an accelerometer at rest reads the reaction to gravity: +1 g on the axis pointing up).
For axis k, with f_up the mean raw reading when +k points up and f_down when it points down:

    offset_k = (f_up + f_down) / 2          counts at zero g
    scale_k  = (f_up - f_down) / 2          counts per g

A tilted desk multiplies both readings by the same cos(tilt), so the offset is unaffected and the
scale is low by ~tilt^2/2 (1 deg -> 150 ppm). The off-axis readings on each face give the
misalignment between each sensor axis and the cube face, in mrad.

Gyro bonus: with axis k pointing up, it sees Earth's rotation about the local vertical,
Omega_E sin(latitude). Half the difference of the gyro means (k up minus k down) estimates it,
because the gyro's own offset cancels if it stayed constant. Expected at Bristol: 0.0033 deg/s.

Usage:  python analysis/calibrate.py data/run_<time>        writes results/calibration_<run>.json
"""
import glob
import json
import os
import sys

import numpy as np

STILL_DPS = 0.5          # gyro spread (deg/s) within a 1 s block, below which the cube is still
MIN_STILL_S = 60         # shortest still stretch accepted for a face
TRIM_S = 5               # seconds dropped from each end of a still stretch (settling)
LATITUDE_DEG = 51.45     # Bristol
EARTH_RATE_DPS = 360 / 86164.1   # one turn per sidereal day
FACES = ["+x", "-x", "+y", "-y", "+z", "-z"]   # the sensor axis pointing DOWN


def load(run, name):
    files = sorted(glob.glob(os.path.join(run, f"{name}_*.csv")))
    return np.vstack([np.loadtxt(f, delimiter=",", skiprows=1) for f in files])


def still_stretches(t, acc_g, gyro_dps):
    """Split the run into 1 s blocks, label each still block with the axis pointing down,
    and join neighbouring blocks with the same label. Returns [(face, t_start, t_end)]."""
    edges = np.searchsorted(t, np.arange(0, int(t[-1]) + 1))
    labels = []
    for i0, i1 in zip(edges[:-1], edges[1:]):
        if i1 - i0 < 50:                                   # gap in the data
            labels.append(None)
            continue
        a = acc_g[i0:i1].mean(0)
        still = gyro_dps[i0:i1].std(0).max() < STILL_DPS and abs(np.linalg.norm(a) - 1) < 0.4   # loose: uncalibrated clones can be 20 % off
        k = int(np.argmax(np.abs(a)))
        labels.append((("+" if a[k] < 0 else "-") + "xyz"[k]) if still else None)
    stretches, start = [], 0
    for i in range(1, len(labels) + 1):
        if i == len(labels) or labels[i] != labels[start]:
            if labels[start] and i - start >= MIN_STILL_S:
                stretches.append((labels[start], start + TRIM_S, i - TRIM_S))
            start = i
    return stretches


def calibrate(run, name, s):
    x = load(run, name)
    t, raw_a, raw_g, raw_T = x[:, 1], x[:, 2:5], x[:, 5:8], x[:, 8]
    acc_g = raw_a * s["acc_g_per_count"]
    gyro_dps = raw_g * s["gyro_dps_per_count"]
    temp_c = eval(s["temp_c"], {"counts": raw_T})
    stretches = still_stretches(t, acc_g, gyro_dps)

    # One mean per face: the LATEST still stretch, so all six come from the calibration session
    # itself (the cube may have sat elsewhere earlier). An earlier visit, if any, is the
    # repeatability check.
    faces, repeat = {}, {}
    for face in FACES:
        mine = [st for st in stretches if st[0] == face][::-1]           # newest first
        if not mine:
            raise SystemExit(f"{name}: no still stretch with {face} down")
        def means(st):
            m = (t >= st[1]) & (t < st[2])
            return dict(t=(st[1], st[2]), a=raw_a[m].mean(0), g=gyro_dps[m].mean(0),
                        T=temp_c[m].mean(), n=int(m.sum()))
        faces[face] = means(mine[0])
        if len(mine) > 1:
            repeat[face] = means(mine[1])

    out = {"faces": {f: {"t_s": v["t"], "samples": v["n"], "temp_c": round(v["T"], 2)}
                     for f, v in faces.items()}, "axes": {}}
    nominal = 1 / s["acc_g_per_count"]
    for k, ax in enumerate("xyz"):
        up, down = faces["-" + ax]["a"], faces["+" + ax]["a"]      # "-x down" = +x pointing up
        offset = (up[k] + down[k]) / 2
        scale = (up[k] - down[k]) / 2
        out["axes"][ax] = {
            "offset_counts": round(offset, 1),
            "offset_mg": round(offset / scale * 1e3, 2),
            "scale_counts_per_g": round(scale, 1),
            "scale_error_pct": round((scale / nominal - 1) * 100, 3),
        }
    off = np.array([out["axes"][a]["offset_counts"] for a in "xyz"])
    sc = np.array([out["axes"][a]["scale_counts_per_g"] for a in "xyz"])

    # Misalignment: off-axis reading on each face, after offset and scale correction, in mrad.
    # Check: corrected |a| on every face should be 1 g to within the misalignment and noise.
    mis, mag = {}, {}
    for f, v in faces.items():
        a = (v["a"] - off) / sc
        k = "xyz".index(f[1])
        mis[f] = [round(float(np.arcsin(np.clip(a[j], -1, 1)) * 1e3), 2) for j in range(3) if j != k]
        mag[f] = round(float(np.linalg.norm(a)), 5)
    out["misalignment_mrad"] = mis
    out["check_corrected_norm_g"] = mag
    out["check_uncorrected_norm_g"] = {f: round(float(np.linalg.norm(v["a"] * s["acc_g_per_count"])), 4)
                                       for f, v in faces.items()}
    out["check_repeat_offaxis_mg"] = {
        f: round(float(np.abs((v["a"] - faces[f]["a"]) * s["acc_g_per_count"]).max() * 1e3), 3)
        for f, v in repeat.items()}

    # Gyro: offsets per face, and the Earth-rate estimate per axis.
    out["gyro_offset_dps"] = {f: np.round(v["g"], 4).tolist() for f, v in faces.items()}
    out["earth_rate_vertical_dps"] = {
        ax: round(float((faces["-" + ax]["g"][k] - faces["+" + ax]["g"][k]) / 2), 4)
        for k, ax in enumerate("xyz")}
    return out


def main():
    run = sys.argv[1].rstrip("/")
    meta = json.load(open(os.path.join(run, "meta.json")))
    expected = EARTH_RATE_DPS * np.sin(np.radians(LATITUDE_DEG))
    results = {"run": os.path.basename(run), "expected_earth_rate_vertical_dps": round(expected, 4),
               "sensors": {}}
    for name, s in meta["sensors"].items():
        r = calibrate(run, name, s)
        results["sensors"][name] = r
        print(f"\n=== {name}")
        print(" axis   offset         scale (counts/g)   scale error")
        for ax, v in r["axes"].items():
            print(f"  {ax}   {v['offset_mg']:+8.2f} mg   {v['scale_counts_per_g']:10.1f}        "
                  f"{v['scale_error_pct']:+7.3f} %")
        print(" |a| before correction:", r["check_uncorrected_norm_g"])
        print(" |a| after correction: ", r["check_corrected_norm_g"])
        print(" misalignment (mrad):  ", r["misalignment_mrad"])
        print(" repeat visit, max off-axis change (mg):", r["check_repeat_offaxis_mg"])
        print(" face temperatures (C):", {f: v["temp_c"] for f, v in r["faces"].items()})
        print(f" Earth-rate estimate (deg/s, expected {expected:.4f}):", r["earth_rate_vertical_dps"])
    os.makedirs("results", exist_ok=True)
    path = os.path.join("results", f"calibration_{os.path.basename(run)}.json")
    with open(path, "w") as f:
        json.dump(results, f, indent=1)
    print("\nwrote", path)


if __name__ == "__main__":
    main()
