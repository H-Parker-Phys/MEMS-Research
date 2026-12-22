"""Convert a Betaflight blackbox log (.BFL) from the flight controller into the same layout as the
Pi logger's runs, so the same analysis code works on all three IMUs.

  python analysis/fc_to_csv.py data/fc_logs/<fetch>/LOG0000N.BFL     -> data/fc_<fetch>_<log>/

Fields used (see logger/fc/bf_config_tiltcube.txt):
  accSmooth[0..2]  accelerometer, raw counts with no filter (acc_lpf_hz = 0); 2048 counts per g
                   at the ICM-20602's ±16 g range ("acc_1G" in the log header)
  debug[0..2]      gyroscope, raw ADC counts (debug_mode = GYRO_RAW); 16.4 counts per °/s at
                   ±2000 °/s. Sensor axes, before Betaflight's board-alignment rotation.
  time             FC clock, microseconds
There is no temperature field, so temp is written as 0.

A log cut short when the FC switches to USB-drive mode ends mid-frame; frames up to that point are
kept. The first frame can lack some slow fields and is dropped if incomplete.
"""
import json
import os
import sys

import numpy as np
from orangebox import Parser


def main():
    path = sys.argv[1]
    p = Parser.load(path)
    names = p.field_names
    want = (["time"] + [f"accSmooth[{i}]" for i in range(3)] + [f"debug[{i}]" for i in range(3)])
    idx = [names.index(n) for n in want]
    rows = []
    try:
        for frame in p.frames():
            r = [frame.data[i] for i in idx]
            if "" not in r:
                rows.append(r)
    except RuntimeError as e:                    # log cut off mid-frame
        print("log ends early:", e)
    x = np.array(rows, dtype=float)
    t = (x[:, 0] - x[0, 0]) * 1e-6
    acc_1g = float(p.headers.get("acc_1G", 2048))

    fetch = os.path.basename(os.path.dirname(os.path.abspath(path)))
    log = os.path.splitext(os.path.basename(path))[0]
    out = os.path.join("data", f"fc_{fetch}_{log}")
    os.makedirs(out, exist_ok=True)
    n = np.arange(len(x))
    table = np.column_stack([n, t, x[:, 1:4], x[:, 4:7], np.zeros(len(x))])
    np.savetxt(os.path.join(out, "icm20602_000.csv"), table, delimiter=",",
               header="n,t_read,ax,ay,az,gx,gy,gz,temp", comments="",
               fmt=["%d", "%.6f", "%d", "%d", "%d", "%d", "%d", "%d", "%d"])
    gaps = np.diff(t)
    meta = {"source": os.path.abspath(path), "frames": len(x), "duration_s": round(float(t[-1]), 2),
            "longest_gap_ms": round(float(gaps.max() * 1e3), 1),
            # frames the FC dropped (SD card busy): each gap of k frame-intervals hides k-1 frames
            "frames_missing_est": int(np.sum(np.round(gaps / np.median(gaps)) - 1)),
            "sensors": {"icm20602": {"nominal_rate_hz": 1000.0, "acc_g_per_count": 1 / acc_1g,
                                     "gyro_dps_per_count": 1 / 16.4, "temp_c": "0 * counts"}}}
    with open(os.path.join(out, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print(f"{len(x)} frames, {t[-1]:.1f} s, ~{meta['frames_missing_est']} dropped, "
          f"longest gap {meta['longest_gap_ms']} ms -> {out}")


if __name__ == "__main__":
    main()
