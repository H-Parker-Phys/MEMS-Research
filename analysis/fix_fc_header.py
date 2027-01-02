"""Fill a blank block in the header of a flight controller log, using a healthy log's header.

A few logs lost one block of header text (the settings list) (one 512-byte sector, probably an SD-card write error): the bytes read
0xFF. Every log was made with the same settings, so the missing text is copied from a healthy log.
Only blank header bytes are changed. The raw file is kept and the result is written next to it.

  python analysis/fix_fc_header.py DAMAGED.BFL HEALTHY.BFL      -> DAMAGED_fixed.BFL
"""
import sys


def header_length(b):
    i = 0
    while b[i:i + 2] == b"H ":              # header lines all start with "H "
        i = b.index(b"\n", i) + 1
    return i


bad_path, good_path = sys.argv[1:3]
bad = bytearray(open(bad_path, "rb").read())
good = open(good_path, "rb").read(100_000)
n = header_length(good)
blank = [i for i in range(n) if bad[i] == 0xFF and good[i] != 0xFF]
for i in blank:
    bad[i] = good[i]

# Check: after the repair the two headers must be identical, or the settings were not the same.
different = [i for i in range(n) if bad[i] != good[i]]
print(f"{bad_path}: filled {len(blank)} blank bytes; {len(different)} header bytes still differ")
if different:
    sys.exit("headers differ: not written")
open(bad_path.replace(".BFL", "_fixed.BFL"), "wb").write(bad)
