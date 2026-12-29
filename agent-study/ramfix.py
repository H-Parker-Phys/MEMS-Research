"""Run as root on the host. Fill free memory with patterns, read back, and retire any 4 KB page
with a stuck bit through the kernel's soft_offline_page (lasts until the host restarts).
Usage: python3 ramfix.py SECONDS [--retire]"""
import ctypes, mmap, os, struct, sys, time
open("/proc/self/oom_score_adj", "w").write("1000")          # if memory runs short, kill this first
retire = "--retire" in sys.argv
end = time.time() + float(sys.argv[1])
P, C = 4096, 1 << 20
libc = ctypes.CDLL(None, use_errno=True)
info = lambda: {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
seen, found, rounds = set(), set(), 0
pm = open("/proc/self/pagemap", "rb", buffering=0)
while time.time() < end:
    size = max(0, info()["MemAvailable"] // 1024 - 700) * C   # always leave the host 700 MB
    if size < 100 * C: print("too little free memory"); break
    m = mmap.mmap(-1, size, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
    base = ctypes.addressof(ctypes.c_char.from_buffer(m))
    bad = {}
    for pat in (0x00, 0xFF, 0x55, 0xAA):
        want = bytes([pat]) * C
        for o in range(0, size, C): m[o:o + C] = want
        for o in range(0, size, C):
            got = m[o:o + C]
            if got != want:
                for i in range(C):
                    if got[i] != pat: bad.setdefault((o + i) // P, []).append((pat, (o + i) % P, got[i] ^ pat))
    pm.seek(base // P * 8)
    ent = struct.unpack(f"<{size // P}Q", pm.read(size // P * 8))
    seen |= {(e & (1 << 55) - 1) for e in ent if e >> 63}
    for pg, errs in bad.items():
        e = ent[pg]; pfn = e & (1 << 55) - 1
        print(f"BAD page {pfn:#x} (physical {pfn * P:#x}): (pattern, offset, flipped) {errs[:4]}", flush=True)
        if retire and e >> 63 and pfn:
            try:
                fd = os.open("/sys/devices/system/memory/soft_offline_page", os.O_WRONLY)
                os.write(fd, hex(pfn * P).encode()); os.close(fd); print("  retired", flush=True)
            except OSError as x: print("  retire FAILED:", x, flush=True)
        found.add(pfn)
    rounds += 1
    del base
    try: m.close()
    except BufferError: pass
    del m
print(f"rounds {rounds}, distinct memory tested {len(seen) * P / 2**30:.2f} GB, bad pages {len(found)}, "
      f"HardwareCorrupted {info()['HardwareCorrupted']} kB, available {info()['MemAvailable'] // 1024} MB")
