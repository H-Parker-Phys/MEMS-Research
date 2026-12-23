"""Log the two IMU breakouts in the tilt cube to CSV files on the Pi.

  LSM6DSOX  I2C bus 1, address 0x6A   accel ±2 g, gyro ±250 °/s, 208 Hz, on-chip FIFO
  MPU-6050  I2C bus 3, address 0x68   accel ±2 g, gyro ±250 °/s, 200 Hz, on-chip FIFO

Both chips sample on their own clocks and buffer into their FIFOs. This script just empties the
FIFOs ~20 times a second, so Python's timing jitter never touches the sample spacing. Each row is
one sample in raw ADC counts; the scale factors are in meta.json. Values are not converted here,
so the analysis sees exactly what the chip produced.

Files go to ~/data/run_<start time>/, one CSV per sensor per hour:
  n          sample index since start (sample time = n / actual rate, fitted in the analysis)
  t_read     Pi clock (s since start) when the batch containing this sample was read
  ax ay az   accelerometer, counts
  gx gy gz   gyroscope, counts
  temp       die temperature, counts (LSM: one reading per batch; MPU: per sample)

Usage:  python3 imu_logger.py [--minutes N]      (no --minutes: run until stopped)
"""
import argparse
import json
import os
import signal
import socket
import struct
import time
from datetime import datetime, timezone

from smbus2 import SMBus, i2c_msg

POLL_S = 0.05          # empty the FIFOs every 50 ms
ROTATE_S = 3600        # new CSV file every hour


class LSM6DSOX:
    """ST LSM6DSOX. Register names and values from the ST datasheet (DS12814)."""
    name, bus_no, addr = "lsm6dsox", 1, 0x6A
    rate_hz = 208.0
    acc_g_per_count = 0.061e-3           # ±2 g
    gyro_dps_per_count = 8.75e-3         # ±250 °/s
    temp_c = "25 + counts / 256"

    def __init__(self):
        self.bus = SMBus(self.bus_no)
        w = lambda reg, val: self.bus.write_byte_data(self.addr, reg, val)
        assert self.bus.read_byte_data(self.addr, 0x0F) == 0x6C, "LSM6DSOX WHO_AM_I mismatch"
        w(0x12, 0x01)                    # CTRL3_C: software reset
        time.sleep(0.05)
        w(0x12, 0x44)                    # CTRL3_C: block data update, register auto-increment
        w(0x10, 0x50)                    # CTRL1_XL: accel 208 Hz, ±2 g
        w(0x11, 0x50)                    # CTRL2_G: gyro 208 Hz, ±250 °/s
        w(0x0A, 0x00)                    # FIFO_CTRL4: bypass mode (clears the FIFO)
        w(0x09, 0x55)                    # FIFO_CTRL3: batch accel and gyro at 208 Hz
        w(0x0A, 0x06)                    # FIFO_CTRL4: continuous mode
        self.pending = {}                # accel and gyro arrive as separate FIFO words
        self.overruns = 0

    def read(self):
        """Return complete samples (ax, ay, az, gx, gy, gz, temp) taken from the FIFO."""
        s1, s2 = self.bus.read_i2c_block_data(self.addr, 0x3A, 2)   # FIFO_STATUS1/2
        if s2 & 0x40:                    # FIFO_OVR_IA: samples were lost
            self.overruns += 1
        words = s1 | ((s2 & 0x03) << 8)
        temp = struct.unpack("<h", bytes(self.bus.read_i2c_block_data(self.addr, 0x20, 2)))[0]
        out = []
        for _ in range(words):
            raw = bytes(self.bus.read_i2c_block_data(self.addr, 0x78, 7))  # tag + 3 × int16
            tag = raw[0] >> 3
            xyz = struct.unpack("<hhh", raw[1:])
            if tag == 0x01:
                self.pending["g"] = xyz
            elif tag == 0x02:
                self.pending["a"] = xyz
            if "a" in self.pending and "g" in self.pending:
                out.append((*self.pending.pop("a"), *self.pending.pop("g"), temp))
        return out


class MPU6050:
    """InvenSense MPU-6050 (GY-521). Registers from the register map RM-MPU-6000A rev 4.2."""
    name, bus_no, addr = "mpu6050", 3, 0x68
    rate_hz = 200.0
    acc_g_per_count = 1 / 16384          # ±2 g
    gyro_dps_per_count = 1 / 131         # ±250 °/s
    temp_c = "36.53 + counts / 340"
    FRAME = 14                           # accel 6 + temp 2 + gyro 6 bytes, in FIFO order

    def __init__(self):
        self.bus = SMBus(self.bus_no)
        w = lambda reg, val: self.bus.write_byte_data(self.addr, reg, val)
        assert self.bus.read_byte_data(self.addr, 0x75) == 0x68, "MPU-6050 WHO_AM_I mismatch"
        w(0x6B, 0x80)                    # PWR_MGMT_1: device reset
        time.sleep(0.1)
        w(0x6B, 0x01)                    # wake, clock from the X gyro PLL (more stable)
        w(0x1A, 0x02)                    # CONFIG: digital low-pass ~94 Hz, gyro samples at 1 kHz
        w(0x19, 0x04)                    # SMPLRT_DIV: 1 kHz / (1 + 4) = 200 Hz
        w(0x1B, 0x00)                    # GYRO_CONFIG: ±250 °/s
        w(0x1C, 0x00)                    # ACCEL_CONFIG: ±2 g
        w(0x6A, 0x04)                    # USER_CTRL: reset the FIFO
        w(0x23, 0xF8)                    # FIFO_EN: temp, gyro x/y/z, accel
        w(0x6A, 0x40)                    # USER_CTRL: enable the FIFO
        self.overruns = 0

    def read(self):
        if self.bus.read_byte_data(self.addr, 0x3A) & 0x10:   # INT_STATUS: FIFO overflow
            # The FIFO holds 1024 bytes, not a whole number of 14-byte frames (73 x 14 + 2). On
            # overflow it drops the oldest bytes and later reads start mid-frame: every column
            # then holds its neighbour's value (seen 21 Dec, files 005 on, found by CASE). So
            # throw the FIFO away and start clean; the lost samples show up as a time gap.
            self.overruns += 1
            self.bus.write_byte_data(self.addr, 0x6A, 0x44)  # USER_CTRL: keep FIFO on + reset it
            return []
        hi, lo = self.bus.read_i2c_block_data(self.addr, 0x72, 2)          # FIFO_COUNT
        n = ((hi << 8) | lo) // self.FRAME
        out = []
        for _ in range(n):
            msg = i2c_msg.read(self.addr, self.FRAME)
            self.bus.i2c_rdwr(i2c_msg.write(self.addr, [0x74]), msg)        # FIFO_R_W
            ax, ay, az, t, gx, gy, gz = struct.unpack(">7h", bytes(msg))
            out.append((ax, ay, az, gx, gy, gz, t))
        return out


class CsvSink:
    """One CSV per sensor, started afresh every ROTATE_S seconds."""

    def __init__(self, run_dir, name):
        self.run_dir, self.name, self.part, self.f = run_dir, name, -1, None
        self.n = 0

    def write(self, t, rows):
        part = int(t // ROTATE_S)
        if part != self.part:
            if self.f:
                self.f.close()
            self.part = part
            self.f = open(os.path.join(self.run_dir, f"{self.name}_{part:03d}.csv"), "w")
            self.f.write("n,t_read,ax,ay,az,gx,gy,gz,temp\n")
        for r in rows:
            self.f.write(f"{self.n},{t:.4f}," + ",".join(map(str, r)) + "\n")
            self.n += 1
        self.f.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=None, help="stop after this long")
    ap.add_argument("--data", default=os.path.expanduser("~/data"))
    args = ap.parse_args()

    start = datetime.now(timezone.utc)
    run_dir = os.path.join(args.data, "run_" + start.strftime("%Y%m%d_%H%M%SZ"))
    os.makedirs(run_dir)
    sensors = [LSM6DSOX(), MPU6050()]
    sinks = [CsvSink(run_dir, s.name) for s in sensors]

    meta = {"start_utc": start.isoformat(), "host": socket.gethostname(), "poll_s": POLL_S,
            "sensors": {s.name: {"i2c_bus": s.bus_no, "address": hex(s.addr),
                                 "nominal_rate_hz": s.rate_hz,
                                 "acc_g_per_count": s.acc_g_per_count,
                                 "gyro_dps_per_count": s.gyro_dps_per_count,
                                 "temp_c": s.temp_c} for s in sensors}}
    with open(os.path.join(run_dir, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print("logging to", run_dir, flush=True)

    stop = []
    signal.signal(signal.SIGTERM, lambda *_: stop.append(1))
    signal.signal(signal.SIGINT, lambda *_: stop.append(1))
    t0 = time.monotonic()
    next_status = 60
    while not stop:
        t = time.monotonic() - t0
        if args.minutes is not None and t >= args.minutes * 60:
            break
        for s, sink in zip(sensors, sinks):
            sink.write(t, s.read())
        if t >= next_status:             # one status line a minute, for journalctl
            print(f"t={t:.0f}s " + " ".join(f"{s.name}: n={k.n} ({k.n / t:.1f}/s) overruns={s.overruns}"
                                            for s, k in zip(sensors, sinks)), flush=True)
            next_status += 60
        time.sleep(max(0.0, POLL_S - (time.monotonic() - t0 - t)))

    meta["stop_utc"] = datetime.now(timezone.utc).isoformat()
    meta["samples"] = {s.name: k.n for s, k in zip(sensors, sinks)}
    meta["overruns"] = {s.name: s.overruns for s in sensors}
    with open(os.path.join(run_dir, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print("stopped:", meta["samples"], "overruns:", meta["overruns"], flush=True)


if __name__ == "__main__":
    main()
