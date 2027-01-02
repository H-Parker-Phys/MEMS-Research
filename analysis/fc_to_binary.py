"""Decode whole flight controller logs (ICM-20602) into compact binary files.

  python analysis/fc_to_binary.py LOG.BFL [...]     -> data/fast/fc_garage/<log>.npz
raw      int16, N x 6: accSmooth[0..2] (2048 counts per g), debug[0..2] = raw gyro (16.4 counts per deg/s)
k        int64, N: sample number on the FC's own clock (gaps in k are missing samples)
step_s   float: time between samples, from the FC's microsecond clock (about 4.027 ms)

Blackbox writes one full sample ("I" frame) and then 7 that hold only the change since the last ("P"
frames). If one is lost, the decoder's values and times are wrong until the next I frame. So only I frames
are used as the clock, through their loop counter: 16 control loops per sample, 128 per group. A group
is kept only if all 8 samples are there and its loop count and duration both fit.
"""
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import orangebox.parser
from orangebox import Parser

# orangebox drops frames whose counter is behind the last one. One damaged frame with a huge counter then
# makes it drop every later I frame (this lost 72 % of LOG00011). The group check below replaces that test.
orangebox.parser.MAX_ITER_JUMP = float("inf")
orangebox.parser.MAX_TIME_JUMP = float("inf")

FIELDS = ["loopIteration", "time"] + [f"accSmooth[{i}]" for i in range(3)] + [f"debug[{i}]" for i in range(3)]
GROUP = 8                     # samples from one I frame to the next
BLOCK = 32768                 # one cluster on the card
LOOPS = 16                    # control loops per sample


def recorded_part(path):
    """Path to the log without the blank space after the recording. The last log on a full card ends in zeros
    followed by other card contents, and orangebox never returns from that. Cuts at the first blank 32 KiB."""
    data = np.fromfile(path, np.uint8)
    blocks = data[:len(data) // BLOCK * BLOCK].reshape(-1, BLOCK)
    blank = np.flatnonzero(~blocks.any(axis=1))
    if not len(blank):
        return path
    cut = os.path.join(tempfile.mkdtemp(), os.path.basename(path))
    data[:blank[0] * BLOCK].tofile(cut)
    return cut


def read_frames(path):
    """All frames as an array: is_I, loop, time_us, six sensor values. Carries on after damaged bytes."""
    p = Parser.load(recorded_part(path))
    col = [p.field_names.index(f) for f in FIELDS]
    chunks, rows, errors = [], [], 0
    while True:
        try:
            for frame in p.frames():
                r = [frame.data[i] for i in col]
                if "" in r or None in r or max(map(abs, r)) > 2**62:
                    continue
                rows.append([frame.type.value == "I", *r])
                if len(rows) == 500_000:
                    chunks.append(np.array(rows, dtype=np.int64))
                    rows = []
            break
        except RuntimeError:                     # end of the file
            break
        except (TypeError, KeyError, ValueError):   # damaged bytes: frames() resumes from where it stopped
            errors += 1
            if errors > 10_000:
                raise
    chunks.append(np.array(rows, dtype=np.int64).reshape(-1, 9))
    return np.vstack(chunks), errors


def convert(path):
    x, errors = read_frames(path)
    first = np.flatnonzero(x[:, 0])
    a, b = first[:-1], first[1:]
    loops = x[b, 1] - x[a, 1]
    us = (x[b, 2] - x[a, 2]) % 2**32             # the clock is a 32-bit counter: wraps every 71.6 min
    per_loop = np.median(us[loops == GROUP * LOOPS]) / (GROUP * LOOPS)
    good = (b - a == GROUP) & (loops == GROUP * LOOPS) & (abs(us / (GROUP * LOOPS * per_loop) - 1) < 0.02)
    start = a[good]
    rows = (start[:, None] + np.arange(GROUP)).ravel()
    k = (x[start, 1][:, None] // LOOPS + np.arange(GROUP)).ravel()
    raw = x[rows, 3:]
    # The cube never moved: a whole group is dropped if any value is far from rest.
    odd = (abs(raw - np.median(raw, axis=0)) > np.array([300] * 3 + [60] * 3)).any(axis=1)
    keep = ~np.repeat(odd.reshape(-1, GROUP).any(axis=1), GROUP)
    k, raw = k[keep], raw[keep].astype(np.int16)
    order = np.argsort(k, kind="stable")
    went_back = int((np.diff(k) <= 0).sum())
    k, raw = k[order], raw[order]
    fresh = np.r_[True, np.diff(k) > 0]
    k, raw = k[fresh], raw[fresh]
    step = LOOPS * per_loop * 1e-6
    os.makedirs("data/fast/fc_garage", exist_ok=True)
    name = os.path.basename(path)[:8]
    np.savez(f"data/fast/fc_garage/{name}.npz", raw=raw, k=k, step_s=step)
    gaps = np.diff(k) * step
    return (f"{name} kept {len(k)} of {len(x)} ({len(k) / len(x):.2%}) = {len(k) * step / 3600:.2f} h over "
            f"{(k[-1] - k[0]) * step / 3600:.2f} h, {1 / step:.3f}/s, jumps > 10 min {(gaps > 600).sum()}, "
            f"odd rows {odd.sum()}, went back {went_back}, damaged spots {errors}")


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool:
        for line in pool.map(convert, sorted(sys.argv[1:], key=os.path.getsize, reverse=True)):
            print(line, flush=True)
