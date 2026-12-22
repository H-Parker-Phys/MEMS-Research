"""Print the flight controller's SD-card state and free space (MSP_SDCARD_SUMMARY, id 79).

Uses MSP, not the CLI, so blackbox logging keeps running. Usage on the Pi: python3 sd_free.py
"""
import struct
import time

import serial

STATES = {0: "not present", 1: "fatal", 2: "card init", 3: "fs init", 4: "ready"}

s = serial.Serial("/dev/ttyACM0", 115200, timeout=1)
s.reset_input_buffer()
s.write(b"$M<\x00\x4f\x4f")                 # header, size 0, cmd 79, checksum = 0 ^ 79
time.sleep(0.3)
r = s.read(64)
i = r.find(b"$M>")
size, cmd = r[i + 3], r[i + 4]
flags, state, err, free_kb, total_kb = struct.unpack("<BBBII", r[i + 5:i + 5 + size])
print(f"state={STATES.get(state, state)} error={err} free={free_kb / 1024:.1f} MB of {total_kb / 1024:.0f} MB")
