# Lab notebook

Dated entries: what was run, what came out, what changed. The failure log at the bottom records
every time the AI got something wrong, and how it was caught.

---

## 2026-12-07 (Mon): scoping and sensor choice

- Proposed the repo structure and weekend schedule (PLAN.md).
- Sensor survey (UK): Adafruit LSM6DSOX chosen as the main device; a generic GY-521/MPU-6050 as a
  cheap, older comparison. Noise figures quoted at this stage were from memory and are **not yet
  checked against the datasheets** (to do: pull both PDFs into `docs/`).

## 2026-12-10 (Thu): inventory, plan update, tilt jig

**Inventory** (INVENTORY.md): the ELEGOO kit contains no IMU. The Matek F405-OSD flight controller
from an old FPV quad carries an ICM-20602 (from retailer specs and ArduPilot docs) and was added
as optional device C.

**Stock check:** LSM6DSOX at Pimoroni, £11.40, in stock (read off the product page on 10 Dec).

**Tilt jig** (`hardware/tilt_jig.py`, notes in `hardware/tilt_jig.md`)
- An 84 mm cube whose six faces set the six calibration orientations. All three devices sit
  inside on one floor deck. Cables leave through a bevelled vertical edge, so nothing lies under
  a resting face.
- Built with build123d (a CadQuery-family library). Outputs: `tilt_jig.stl` / `tilt_jig.step`,
  with box and lid on one plate.
- Checks run: the model exports as two closed bodies (box 84.0 × 84.0 × 79.0 mm, lid 5 mm). Read
  the 4-view preview and found the LSM6DSOX ~1.3 mm from the FC board edge, so moved both breakouts
  +2.5 mm in X. Slicer check (Bambu Studio CLI, P1S, PLA, 0.20 mm Standard): **2 h 18 m, 100.7 g**,
  no warnings.
- Error budget (in tilt_jig.md): FDM squareness of ~3 mrad matters only at second order for scale
  and offset (1 − cos θ ≈ 5 ppm); a table 1° off level gives ~150 ppm, so level the surface.
- Still unverified: breakout hole patterns (LSM 20.32 × 12.70 mm; GY-521 15.5 mm, which varies
  between clones). Measure them with calipers when the boards arrive.

## 2026-12-10 (Thu, later): print file

- Built `hardware/tilt_jig.3mf` (Bambu Studio project, one plate: Box + Lid objects, PLA, 4 walls).
  Slice check: **2 h 36 m, 131.9 g**, no warnings (101 g with default walls).
- First attempt failed to slice: the flipped lid's STL sat at z = −84…−79, below the bed, because
  the project builder keeps raw coordinates. Fixed by moving the lid to z = 0 before export.

## 2026-12-14 (Mon): plans merged, B parts chosen

- Parts for A are in hand (LSM6DSOX, GY-521, microSD for the FC). The tilt jig is printed.
- Merged the two plans: PLAN.md now carries Plan 2's Workstream B (a home-built Michelson
  interferometer, a hacksaw-blade cantilever and the optomechanical model) next to A.
  Workstream C (IBM qubits) and the agent study stay in Plan 2.
- Decision: the cheap 650 nm "5 mW" laser module, treated as Class 3R (precautions in PLAN.md).
- Shopping list for B written (PLAN.md). Points added beyond Plan 2's list:
  - The beamsplitter must be **non-polarising**.
  - Capacitors: the kit card lists none.
  - A small lens to spread the fringes over the 2.7 mm photodiode.
  - Equal arm lengths, because cheap diode lasers have a short coherence length.
- Derived starting values (to check on the bench):
  - TIA R_f = 1 kΩ, C_f = 100 nF (~1.6 kHz bandwidth);
  - bare hacksaw-blade cantilever (100 × 12.7 × 0.6 mm steel), f₁ ≈ 49 Hz from Euler–Bernoulli.

## 2026-12-18 (Fri): A only, for now

- Short on time, so Workstream A gets finished first. B (bench and model) moves to January 2027.
  C (IBM qubits) waits until A ships. The FC is dropped from A unless time is left over.
- PLAN.md has a 4-day A-only schedule.

## 2026-12-18 (Fri, later): assembly guide; the LSM6DSOX mount was wrong

- Read the real LSM6DSOX geometry from Adafruit's own PCB file (`Adafruit_LSM6DSOX.brd`, Eagle XML,
  github.com/adafruit/Adafruit-LSM6DSOX-PCB):
  - board 25.4 × 17.78 mm;
  - **two** 2.5 mm mounting holes at (2.54, 15.24) and (22.86, 15.24);
  - 9-pin header at y = 2.54 (VIN, 3Vo, GND, SCL, SDA, DO, CS, INT1, INT2);
  - 5-pin aux header between the holes.
- The printed jig has four LSM standoffs. Two match the holes. One lands under the unused INT2 pad,
  which is fine as a flat support. One lands under VIN, which would tilt the board.
- Fix without reprinting: cut off the standoff under VIN, and solder only pins VIN–SDA, so the board
  sits on three points.
- Wiring: the GY-521 moves to its own software I2C bus (i2c-gpio, GPIO 23/24, bus 3). That way
  eight F–F jumpers reach the Pi header directly, with no splitter board.
- Assembly guide rendered from the model: `hardware/assembly/` (build_manual.py → index.html).
- Model change for any reprint (rev B): LSM mount = 2 screw standoffs + 1 support; drop the VIN standoff.

## 2026-12-18 (Fri, afternoon): flight controller back in

- The Matek F405-OSD (ICM-20602) goes into the cube now, while it's open, so it shares the tilt
  calibration and the overnight runs. It was added to the assembly guide as step 6 (mount) and
  step 9 (logging set up over USB from the Mac).
- Rubber grommets come out: soft mounts isolate motor vibration in flight, but here the IMU has to
  move rigidly with the cube.
- The Pi isn't on the network yet. Over ~8 min, 5 SSH attempts with backoff all failed, and a sweep
  of 10.10.10.0/24 found no Raspberry Pi MAC. Proposed reflashing with Wi-Fi set in Raspberry Pi Imager.

## 2026-12-18 (Fri, evening): Pi up, both sensors answer

- Pi 3B reflashed: Raspberry Pi OS Lite 64-bit (Debian 13 trixie), Python 3.13, hostname hp-pi,
  10.10.5.19 (UniFi reservation). The `ssh pi` alias now points there.
- I2C set up by logger/setup_pi.sh: bus 1 (pins 3/5) for the LSM6DSOX, and software bus 3 on
  GPIO 23/24 (pins 16/18) for the GY-521. Written to config.txt, and also loaded into the running
  system with dtparam/dtoverlay, so no restart was needed. The first restart will confirm it sticks.
- i2cdetect: 0x6A on bus 1, 0x68 on bus 3. WHO_AM_I: LSM6DSOX 0x6C, GY-521 0x68, both the expected IDs.

## 2026-12-18 (Fri, evening): flight controller reflashed and logging

- The F405-OSD ran Betaflight 3.1.7 (2017), which only records while armed. Built Betaflight 2026.12.2
  from source for MATEKF405STD: no ready-made file for this board, and STD has the same SPI pins
  (gyro SPI1/PC2, SD SPI3/PC1) and the same ICM-20602. Flashed from the Pi with dfu-util and a mass
  erase. To enter DFU on 3.1.7, send a single `R` over MSP: the CLI has no `bl` command yet.
- SD card: 64 GB exFAT was "no FAT MBR partitions". Reformatted as FAT32 with an MBR partition table, and now "FS: Ready".
- Logging: blackbox_mode ALWAYS, 1 kHz, raw gyro counts in debug[0..2] (GYRO_RAW), accel unfiltered.
  Settings in logger/fc/bf_config_tiltcube.txt. Why raw counts: the normal gyro field is in deg/s ×10
  (0.1 °/s steps), too coarse next to the expected ~0.1 °/s rms noise. Raw counts step 0.061 °/s.
- Check: SD free space fell 4 MB in ~4 min (it is released in 4 MB chunks), so about 1 MB/min.
  Not yet confirmed by reading a log file off the card.
- Later: confirmed. Logs come off without opening the cube: the `msc` CLI command makes the FC reboot
  as a USB drive, the Pi mounts it, and a power-cycle of just that USB port (uhubctl, hub 1-1 port 2)
  brings it back to normal logging. All in logger/fc/fetch_fc_logs.sh. Speed: 29 MB in 100 s
  (~0.3 MB/s), so a 12 h log (~0.7 GB) takes ~40 min. Header checked: right firmware, board and rates.

## 2026-12-18 (Fri, evening): breakout logger

- logger/imu_logger.py: LSM6DSOX at 208 Hz and MPU-6050 at 200 Hz, both ±2 g / ±250 °/s, read from
  their FIFOs every 50 ms and written as raw counts to hourly CSVs. Runs as a systemd service from
  power-on (imu-logger.service). logger/check_run.py does the quick sanity check.
- 30 s bench test, no FIFO overruns:
  - LSM6DSOX: 212.7 samples/s against a nominal 208 (+2.3 %). Its internal clock is trimmed only
    roughly. The FREQ_FINE register (0x63) gives the factory-measured ODR error, worth reading
    to check this. The analysis will use the fitted rate, not the nominal one.
  - |a| = 1.013 g on the LSM6DSOX, but only 0.802 g on the MPU-6050. 20 % low is beyond the
    MPU-6050's datasheet zero-g offsets. A clone part is likely. The tilt calibration measures
    exactly this (offset and scale per axis), so it's a finding, not a blocker.
  - Cross-check: at t = 14-16 s both sensors saw the same z-rotation change (-0.88 and -0.87 °/s),
    i.e. the cube was nudged ~1.7°. Two independent sensors agreeing on a real event = good sign.

## 2026-12-18 (Fri, evening): six-face tilt calibration of the breakouts

- Cube turned through all six faces on the desk, 122-292 s still on each, using logger/face_watch.py
  as a timer. analysis/calibrate.py finds the still stretches itself, so no hand-kept timings.
  Results in results/calibration_run_20261218_153802Z.json.

| | LSM6DSOX offset | scale error | MPU-6050 offset | scale error |
|---|---|---|---|---|
| x | +1.5 mg | +0.94 % | +89.2 mg | -0.35 % |
| y | -25.2 mg | +0.32 % | +8.8 mg | +1.06 % |
| z | +4.4 mg | +0.76 % | **-215.2 mg** | +2.63 % |

- Correction to the 30 s test entry above: the MPU-6050's "|a| = 0.80 g" was not a 20 % scale error.
  It is a -215 mg offset on z (reads 0.81 g with z up, 1.25 g with z down). The MPU-6050 datasheet
  allows about ±80 mg on z, so this part is out of spec, likely a clone.
- Checks:
  - |a| after correction is 1.0000-1.0008 g on all 12 sensor-faces (0.978-1.250 g before).
  - Off-axis readings, 1-38 mrad. The half-difference of opposite faces gives the board's own
    misalignment. The half-sum is shared by both boards, about 15 mrad on the z-face pair, so it's
    the cube or desk (~0.9° tilt). That costs only 1 - cos(15 mrad) = 110 ppm in scale.
  - Temperature during the calibration: 27.3-29.6 °C.
- Earth's rotation is not visible yet. The expected vertical component is 0.0033 °/s at 51.45° N.
  The estimates were LSM -0.015/-0.001/-0.003 °/s and MPU up to 0.58 °/s. The gyro offsets move by
  more than that between faces: temperature moved by up to 1.7 °C, and the MPU's gyro reacts to
  which way gravity points (0.58 °/s per g on z, against a datasheet 0.1 °/s/g). The overnight Allan
  deviation will show whether the LSM's offset is ever stable enough to see 0.0033 °/s.
- Flight controller: no calibration data. Its SD card's file system was corrupted (see failure log).

## 2026-12-18 (Fri, night): FC card reformatted remotely, logging verified end to end

- Writing through Betaflight's USB-drive mode fails under bursts: a plain mkfs.vfat gave "device
  offline" write errors part-way through. That is the likely cause of the earlier corruption too.
  logger/fc/format_fc_card.sh caps writes at 4 KB and writes only the ~15 MB of FAT32 metadata
  (built in an image file first). Read back identical, fsck clean.
- Power-cycling the FC's USB port sometimes leaves the SD card in "Startup failed" (2 of ~4 times
  today), while a software restart (leaving the CLI) brings it up. logger/fc/fc_restart.sh does the
  power-cycle, then software restarts until the card reports ready.
- Fetched a fresh log and decoded it with orangebox: 159,019 frames over 160.6 s = 990/s. That's
  1 % under 1 kHz, matching the gyro clock that `status` reports (7943 Hz, not 8000). Uncalibrated
  |a| = 0.979 g. Accel std 1.6 mg, raw gyro std 0.08 °/s.
- Rough check against the ICM-20602 datasheet: 0.08 °/s over the ~250 Hz hardware filter
  (noise bandwidth ≈ 1.57 × 250 Hz) gives ≈ 0.004 °/s/√Hz, the datasheet's typical density.
  The bandwidth is assumed, so this is a check, not a measurement.
- Caveats:
  - The longest gap between frames is 39 ms, so the SD card occasionally can't keep up and frames
    are dropped. Count these in the analysis.
  - The log file stops at 4 MB (~160 s), but the FC had logged for longer. Betaflight updates the
    file's recorded size in 4 MB steps, and switching to drive mode doesn't close the log, so up to
    ~4 min at the end of each log is lost. For overnight runs, fetch only after the run.

## 2026-12-18 (Fri, night): second six-face session, all three IMUs

- analysis/fc_to_csv.py turns a blackbox log into the same CSV layout as the Pi logger, so
  calibrate.py runs unchanged on the FC. Log: 1,291,519 frames over 1306 s, ~5,679 dropped (0.4 %),
  longest gap 43 ms.
- ICM-20602 (flight controller): offsets +2.6 / +1.1 / -20.9 mg, scale errors +0.15 / +0.27 / -0.13 %.
  |a| after correction 0.99999-1.00012 g. Best of the three sensors on scale.
- Repeatability of the breakouts, session 1 -> session 2, same desk, ~5 h apart:
  - LSM6DSOX: offsets within 0.5 mg on x/y and 1.75 mg on z. Scale errors within 0.02 % on x/y
    and 0.15 % on z.
  - MPU-6050: offsets within 0.3 / 3.4 / 5.6 mg. Scale errors within 0.05 / 0.01 / 0.14 %.
  - Both sensors move most on z, so the lid/floor faces repeat least well. The two z scale changes
    have opposite signs (+0.15, -0.14 %), so it isn't desk tilt, which lowers both.
- Earth rate still not resolved. The FC z estimate (0.0035 °/s against 0.0033 expected) is a
  coincidence: its x and y estimates are off by 0.03-0.04 °/s.
- The Pi restarted at 20:26 UTC, cause unknown: the journal was RAM-only (Raspberry Pi OS sets
  Storage=volatile). Now persistent (/etc/systemd/journald.conf.d/50-persistent.conf).
  No undervoltage flags since. Good side effect: both I2C buses came up by themselves after the
  restart, so the config.txt changes persist.

## 2026-12-18 (Fri, 22:32 UTC): overnight run 1 started on the slab

- Cube on the paving slab, lid up (sensor -z down), Pi beside it on its own supply, Wi-Fi.
  Indoors, in a quiet bedroom. The slab sits on tennis balls as a vibration isolator.
  Consequences for the analysis:
  - The mass-spring resonance, estimated at 5-15 Hz plus rocking modes, should appear as a
    PSD peak.
  - Creep of the balls can tilt the slab slowly. That reads as drift on the horizontal accel
    axes (1 mrad = 1 mg), so separate the part common to all three IMUs (slab tilt) from the
    part unique to each one (sensor) before quoting accel bias instability.
  - Heating cycles give a temperature swing, enough to estimate offset temperature coefficients.
  throttled=0x0, CPU 40 °C, sensors 21-22 °C (28 °C indoors earlier).
- Breakouts: ~/data/run_20261218_223216Z. FC: log started at the Pi's boot (~22:30 UTC), card
  ready and filling (8 MB in 4 min).
- First 2 min on the slab, against the desk: LSM6DSOX accel noise 0.8-1.0 mg (desk 3-6 mg),
  gyro 0.03 °/s.
- Fixed before the run: the logger started before the network clock synced, so the first slab run
  was named 21:11 instead of 22:30. The unit now waits for time-sync.target
  (systemd-time-wait-sync enabled), and the logger was restarted at 22:32 with the right name.

## 2026-12-20 (Sun, 23:18 UTC): run restarted in the garage (garage run 1)

- The bedroom runs (18-20 Dec) are not usable as the main dataset: too much movement in the room,
  the cube had to be moved, and the upstairs power was cut once. Breakout data kept in
  data/run_20261218_223216Z, run_20261219_115308Z, run_20261219_162256Z (14 h, 5 h, 5 h);
  FC logs LOG00004-7 left on the card.
- The FC had stopped logging partway through each bedroom run (704 MB of logs, ~7.5 h at 1 kHz,
  against ~24 h of breakout data). Cause not known: no log of when it stopped. See failure log.
- Betaflight's FREESPAC.E is capped at 4 GiB (FAT32's maximum file size), whatever the card size.
  So all logs share 4 GiB, and 3.36 GB is left. At 1 kHz (~1.6 MB/min) that lasts ~36 h.
  - FC log rate cut to 250 Hz (blackbox_sample_rate 1/16), enough for ~6 days.
  - Cost: Betaflight decimates without filtering, so noise above 125 Hz folds into the band.
    Measured on the 1 kHz calibration log (+z face, decimated by 4): in-band density at 2-40 Hz
    goes up x1.52 (gyro) and x1.38-1.47 (accel). Divide FC noise densities by these factors.
- New watchdog: fc_watch.sh, run every 10 min by fc-watch.timer. It records SD state and free
  space in ~/data/fc_watch.csv, and restarts the FC if the card isn't ready or the free space
  hasn't changed for 30 min.
- Start: breakouts ~/data/run_20261220_231801Z at 23:18:01 UTC. The FC was restarted at ~23:17
  with the new rate, so it is on a new log file (LOG00008 or later).
  - Setup: back corner of the garage, on the slab. 18.0-18.2 °C at the start; the garage swings
    more than indoors, which gives a temperature range for offset coefficients.
  - First 2 min: LSM6DSOX accel noise 0.77-0.86 mg, gyro 0.027-0.032 °/s. MPU-6050 accel noise
    1.9-3.1 mg, gyro 0.04 °/s. No FIFO overruns, rates 212.4 / 200.2 per s.
  - Planned length: 4 days or more.
- FC fill rate at 250 Hz: 4 MB every 10-12 min (~0.36 MB/min), so 3.3 GB lasts ~6 days.
  Free space stayed flat for one 10-min interval at most, so the 30-min stall rule has margin.
- 01:21:54 UTC: the FC's SD card went to state "fatal" mid-run, with no USB event or power
  warning before it. The watchdog restarted the FC, and it was logging again at 01:22:07 with
  ≤10 min lost. This is the likely cause of the bedroom dropouts. The gaps will show up in the
  logs, so keep counting them as the run goes.
- 22 Dec 12:42 UTC check (37.4 h in, reached through checkmk because the Teleport VPN route to
  the Pi was failing):
  - The Pi hasn't restarted since 20 Dec 22:56. throttled=0x0, 21 GB free.
  - Breakouts: rates 212.4 / 200.1 per s. FIFO overruns are now 19 (LSM) and 73 (MPU), up from
    0 in the first hours. Size the gaps they leave before the Allan analysis.
  - FC: the card went "fatal" 3 times (01:21, 04:06, 10:15 on 21 Dec), the watchdog recovered it
    within 13 s each time, and none since. 752 MB used in 37.3 h (0.34 MB/min), so the 2.6 GB
    left lasts ~5 more days.

## 2026-12-23 (Wed): CASE, the Hermes experiment manager, set up

- Plan 2 gives an always-on Hermes agent the job of keeping the experiment alive and analysing it.
  The existing Hermes agent (TARS, the house agent) has house-wide powers, which breaks Plan 2's
  isolation rule, so the experiment gets its own agent: CASE.
- Host: LXC 106 on node1, 10.10.10.9, Debian 13, Hermes Agent v1.0.8, user `case`. Model: Claude
  Sonnet 5.5 through the same Anthropic API key as TARS (Harrison's choice).
- Rules: agents/case/AGENTS.md (tiers 0-3, root-owned on the host). Persona: agents/case/SOUL.md.
- Pi access: account `case` with read-only ACLs on the data and code, plus sudo for exactly
  restarting and checking imu-logger, reading its journal, the FC state query, and the FC fetch
  script (Tier 2, asks first). Tested: reads work, other sudo is refused.
- Test prompt: it named itself and quoted its Tier 3 row word for word, so it is reading its rules.
- Still to do: a GitHub key so CASE can commit, cron jobs (hourly health check, nightly report),
  and connecting the Hermes desktop app over SSH.
- Most of the setup ran over a Teleport VPN that dropped every few minutes (Harrison away). Most
  steps needed retries; ssh through checkmk was the most reliable route.

## 2026-12-23 (Wed, 12:03 UTC): logger restarted with the MPU-6050 FIFO fix (garage run 1, part 2)

- CASE's first morning report found the MPU-6050 columns shifted by one 16-bit word from
  run_20261220_231801Z file 005 on (~21 Dec 04:00). Confirmed by hand: "temperature" 74.6 °C
  = (74.6-36.53)x340 = 12,944 counts = az; "gx" -49 °/s = the temperature word. Cause: the logger
  counted FIFO overflows but didn't reset the FIFO, and 1024 bytes isn't a whole number of
  14-byte frames. The data is shifted, not lost; realign it before analysis. LSM6DSOX unaffected
  (tagged FIFO).
- Fix: on overflow, reset the FIFO and drop that read (commit d8b5a35). Deployed and the logger
  restarted at 12:03:41 UTC, Harrison's call. The run continues in a new folder:
  **run_20261220_231801Z (part 1, 60.8 h) + run_20261223_120342Z (part 2)**. Same setup, not
  touched; the gap is a few seconds. The FC wasn't restarted and keeps its own log.
- Check of part 2 after 90 s: MPU |a| 0.7805 g raw (same as part 1's clean files), temperature
  17.36-17.48 °C, 0 overruns, rates 212.9 / 200.4 per s. The first 2 MPU rows after the device
  reset are a settling transient (first row az 0.195 g, 29.6 °C), so trim them in analysis.
- To do: analysis/realign_mpu.py for part 1 (find the word offset per stretch from the
  temperature word), and a per-column range check in check_run.py.

## 2026-12-29 (Tue): run extended to 31 Dec, CASE repaired

- Harrison's call: keep the run going 2 more days, to about 12:30 UTC on 31 Dec, and use them to
  see how useful a working CASE is. Run so far: 8.5 days, no Pi restart since 20 Dec.
- MPU FIFO fix holds: the end of all 144 finished hourly files of part 2 is in range for both
  sensors, with 371 MPU overflows so far. Garage 15.4-20.6 C.
- The FC stopped logging on the evening of 27 Dec: Betaflight's 4 GiB is full. This is expected,
  not a fault. It has ~7 days of data, with 11 SD-card failures recovered by the watchdog.
  The extra 2 days have no FC data. Do not restart it, fetch it or format it.
- CASE pushed no report from 24 to 29 Dec. Causes:
  - Out of memory on 25, 26 and 27 Dec: node1's kernel log shows a Python process killed at
    1.8-1.9 GB each time, right after 07:30. Matches check_run.py, which loaded the whole run.
  - The data copy was a step in the model's job. It took too long, and the disk was too small.
  - The log has 44 "died at launch" errors (exit -11, 27-29 Dec, mostly hourly checks), and some model calls were rejected
    ("Invalid signature in thinking block"). Both look like Hermes faults. Not explained.
- Changes, all on 29 Dec:
  - check_run.py reads one file at a time, has --last N, counts gaps, and checks every column's
    range. Tested: clean data passes, a copy shifted by one word fails (74.9 C, |a| 0.07 g).
  - The copy is now a plain hourly timer (case-sync.timer). CASE only judges the results.
  - pi_health.sh reports "FC card full" as yes/no. It was a count that rose every 10 minutes,
    so it called the model every hour for nothing.
  - Container disk 16 -> 32 GB, and Hermes updated. Snapshot pre_fix_20261229 allows rollback.
- **CASE's launch crashes: faulty RAM in its host (node1), not Hermes.** The host's kernel log has 96
  crashes since 24 Dec, 92 of them at one instruction address, and today `bash` crashed too. A pattern
  test of 1 GB in CASE's container found one stuck bit (bit 30 of one word), wrong in 30 of 30
  reads. Only 1 of the host's 8 GB has been tested. The rejected model calls are still unexplained.
  - The out-of-memory kills on 25-27 Dec are separate: those were check_run.py.
  - Raw data is safe: the originals are on the Pi. CASE's copies passed through this RAM, so
    compare checksums with the Pi before using them.
  - Fixed for now, by 12:45 UTC: found the physical page (0x1cd1ff) and retired it with Linux's
    soft_offline_page. A second sweep of 2.1 GB found nothing else. This is lost if node1
    restarts, and the RAM needs replacing. Full account: agent-study/findings.md.
- **CASE's data copy checked against the Pi:** 409 of 410 finished files identical. `lsm6dsox_041.csv`
  had 4 bytes with one bit flipped, copied before the RAM fix. Copied again; it now matches.
- **CASE is running, but its model calls are refused:** the API key reached its monthly limit (first refusal
  13:43 UTC, access due back 1 Jan). The test morning report failed for this reason. Recording and
  the hourly copy do not need the API.
- **API limit raised by Harrison; CASE's test report worked** (19:48 UTC) and is pushed. Marked against the
  raw data in agent-study/findings.md: numbers right, but it called the known MPU offset "cause unknown".
- **Short pauses in the logger, found through CASE's report.** In the last 25 files the LSM has 101 gaps over
  0.3 s (longest 6.0 s) and the MPU 56 (longest 7.4 s), bunched into certain hours. The sensors'
  buffers cover most of this: about 0.02 % of LSM samples and 0.08 % of MPU samples are missing. They
  go back to the first hour. Cause unknown. The sample counter n does not show the losses, so
  the Allan analysis must find gaps from t_read, not n.
- For the agent study: CASE before and after 29 Dec are different setups. Score them separately.

## 2026-12-30 - Pi lost its Wi-Fi for 20 hours, kept recording

- **The Pi's Wi-Fi stopped at 03:00 UTC** while switching between two access points; after that every attempt
  to join failed inside the Wi-Fi driver. The logger was not affected.
- Harrison restarted the Pi at about 22:57 UTC. That ended part 2 (`run_20261223_120342Z`): 7.45 days, up to
  22:57:54. With part 1 that is 9.98 days of breakout data. Only the last moment of each file is
  damaged: blank bytes at the end of both, and a broken final row in `mpu6050_178.csv`.
- **Part 3** (`run_20261230_225857Z`) started by itself at 22:58:57.
- The garage cooled to about 13.7 °C this afternoon (LSM6DSOX sensor). Offsets moved with it; noise did not.
- CASE reported "Pi unreachable" at 07:31. The hourly copy had been failing since 03:57.

## 2027-01-02 - Garage run finished: 12.0 days, all data on the Mac

- **Breakout sensors:** recording stopped at 23:20:01 UTC on 1 Jan by a timer on the Pi. 12.0 days recorded, in
  three parts (2.53 + 7.45 + 2.01 days). All 578 CSV files match the Pi's originals by checksum.
- **Flight controller:** 12 garage logs (LOG00010-21, 3.5 GB) copied off and checksummed. The first 30,000
  frames of each decode (about 247.5/s). The rest of each log has not been decoded yet.
- LOG00012 and LOG00015 had one blank 512-byte sector in the header. Filled from LOG00013, which has the same
  settings, with `analysis/fix_fc_header.py`. Raw files kept.
- **Bedroom logs (1-9, not used for the main result):** 5 and 6 stop at 34 MB of 247 and 117 MB, because
  the card's file table ends there. The rest may still be on the card, so do not format it yet.
- Node1 has needed no restart, so its memory workaround is still in place.

## 2027-01-02 - Noise analysis of the garage run, and damaged FC copies recovered

**Setup:** the cube and Pi sat on a large stone tile on four tennis balls in the garage, as in the bedroom.

**Results** (`analysis/noise.py`, full tables in `results/noise_garage.json`; 12.0 days of each breakout, 6.76 days of the FC):

| | LSM6DSOX | MPU-6050 | ICM-20602 (FC) |
|---|---|---|---|
| Accel noise x/y/z, ug/rtHz | 86 / 78 / 74 | 201 / 197 / 320 | 108 / 98 / 91 (measured 153 / 139 / 129) |
| Datasheet typical | 70 | 400 | 100 |
| Gyro noise x/y/z, mdps/rtHz | 3.7 / 3.4 / 3.2 | 5.3 / 4.8 / 5.3 | 4.2 / 4.5 / 4.5 (measured 6.4 / 6.8 / 6.9) |
| Datasheet typical | 3.8 | 5 | 4 |
| Lowest Allan deviation, accel, ug | 27 / 27 / 55 | 25 / 30 / 44 | 19 / 15 / 37 |
| Lowest Allan deviation, gyro, mdps | 0.70 / 0.59 / 0.63 | 1.13 / 1.65 / 0.95 | 1.9 / 1.4 / 2.0 |
| Accel drift over ~6 h, ug | 74 / 183 / 100 | 356 / 808 / 1253 | 119 / 36 / 562 |
| Gyro drift over ~6 h, mdps | 52 / 6.8 / 4.0 | 40 / 30 / 39 | 46 / 56 / 13 |

- White noise is from the spectrum at 3-9 Hz. The FC's was measured high because Betaflight logs every 4th
  sample with no filter, which folds higher frequencies in. It is divided by the calculated factor (gyro 1.52,
  accel about 1.42, which ranges from 1.38 to 1.47 by axis and frequency). That correction is calculated, not measured.
- Lowest and ~6 h values are as recorded, with no temperature correction. The ~6 h values rest on few
  window pairs (41 for the breakouts, 12 for the FC), so read them as rough sizes. Bias instability = lowest / 0.664.
- None of the three datasheets gives a bias instability, so there is nothing to compare those rows with.
- Most of the LSM's gyro x drift follows its own temperature (58.9 mdps per C): a straight-line correction takes
  it from 52 to 5 mdps at ~6 h. The same correction hardly helps the MPU's z accelerometer (1253 to 1193 ug).
- The MPU-6050's accelerometer is quieter than its typical figure. Its z axis is 1.6 times noisier than x and y.

**Checks:** own Allan code matches NIST's published 1000-point example, synthetic white noise and random walk, and
allantools on real data (`analysis/check_allan.py`, worst difference 2e-16). The short and long passes agree within
2 % up to 10 s. All 12 FC logs agree within about 4 % at 1 s.

**FC copies were damaged.** The FC's USB link returned about 1 in 100 blocks of 512 bytes wrong, different ones each time.
Two fell in the card's file index, so the copies of LOG00012 and LOG00013 repeated the same 32 MB over and over
after 52 and 140 MB: about 3.5 h and 33 h of data missing. Bedroom LOG00004-6 were hit too. Fixed by reading both logs straight from their place
on the card, without the index (the logs are stored in one piece; `logger/fc/read_log_raw.sh`). LOG00012 now gives 5.96 h and LOG00013 39.4 h. The
remaining bad blocks cost about 1 % of samples; the decoder drops those groups.
LOG00021 ends at 161.5 MB; the rest of that file is blank card space and is cut off before decoding.

**Corrections to earlier entries:**
- "3.5 GB copied off and checksummed" was true but meant little: the checksum was of the first copy, already damaged.
- Bedroom logs 5 and 6 do not end at 34 MB on the card. That was the same fault in the file index.
- The FC's true rate is 248.3 samples/s, not 247.5.
- The MPU-6050's +/-80 mg offset is a typical figure, not a limit, so its large z offset is not "out of spec".

---

## Failure log

| Date | What the AI got wrong | How it was caught | Fix |
|---|---|---|---|
| 2026-12-07 | Said the ELEGOO "Most Complete" kit "probably" contained a GY-521 and that it would cover the cheap comparison device | Harrison photographed the kit's contents card: no GY-521 (the card matches the smaller kit) | Recommendation changed to buy a GY-521 (~£4) |
| 2026-12-10 | Placed the jig's breakout standoffs so the LSM6DSOX sat ~1.3 mm from the FC board edge | AI's own read of the 4-view preview before delivery | Moved both breakouts +2.5 mm in X |
| 2026-12-10 | Ran the CAD script in the existing 3D-printing venv under `~/Documents` without checking it; the import hung for 5+ min at ~0 % CPU | Stack dump showed it blocked reading a file; `ls -lO` showed 16,257 of 28,057 venv files were iCloud "dataless" placeholders | Gave this project its own `.venv` outside iCloud. Lesson: low CPU plus a hang means I/O, so check where the files live |
| 2026-12-14 | Worked from the brief pasted into this session and never read the separate "Plan 2" doc (8 Dec), which defines Workstream B as a physical Michelson build. Then read "A/B/C" as the three IMUs and told Harrison B needed no parts | Harrison asked directly whether Plan 2 lists interferometer parts; reading the doc confirmed it | Merged Plan 2's B into PLAN.md. Lesson: when the user refers to "the plan", find every plan doc before answering |
| 2026-12-18 | Designed the jig's LSM6DSOX mount from an assumed 4-hole Adafruit pattern ("VERIFY" in the script) and printed it without checking | Checked Adafruit's PCB file before writing the assembly guide: only 2 holes, and one jig standoff sits under the VIN pin | Cut that standoff off and solder 5 pins only. Lesson: board files are public, so check them before printing, not after |
| 2026-12-18 | Guessed SSH usernames in a quick loop instead of asking Harrison | UniFi threat management started blocking the Mac from the Pi | Exception added in UniFi. Lesson: ask for login details; never loop over guesses |
| 2026-12-18 | Said the FC was logging through the 10-min test. Its SD card had failed to start after the fetch script power-cycled it, so nothing was recorded | Went to fetch the FC log for comparison; msc reported no storage and status said "SD-CARD: Startup failed" | fetch_fc_logs.sh now waits for the SD card to report ready, retries once, and fails loudly. Lesson: check the thing that matters (SD ready), not a proxy (USB is up) |
| 2026-12-18 | Lost the flight controller's calibration data: its SD card file system was corrupted (LOGS folder gone, unreadable garbage entries) | fetch_fc_logs.sh found no LOGS folder when copying after the calibration | Most likely cause: my --clear option, which deleted Betaflight's pre-allocated FREESPAC.E from Linux, and a failed card start on the next boot. Not proven. --clear is being removed; reformat the card and repeat the FC faces |
| 2026-12-18 | Told Harrison all three IMUs were recording overnight on the strength of one check at the start (FC card filling). Nothing watched the FC afterwards, and its log stopped partway through every bedroom run: ~7.5 h of FC data against ~24 h of breakout data | Listing the card on 20 Dec before the garage restart: LOG00004-7 add up to 704 MB, ~7.5 h at 1 kHz | fc_watch.sh + fc-watch.timer check every 10 min that the FC log is still growing and restart the FC if not. Lesson: a multi-day run needs a check that runs for the whole run, not just at the start |
| 2026-12-23 | Morning job's first `tasks.csv` row was committed with only the estimate because my script crashed; the report also said rsync was "still going" when it had stopped (partial file 012, 467 MB of 4.4 GB copied) and the row logged errors=0 | Next session checked `ps` and the repo | Row fixed in a second commit; rsync restarted. Lesson: check the process is alive before reporting it as running |
| 2026-12-23 | Wrote the MPU-6050 logger to count FIFO overflows but not reset the FIFO. The 1024-byte FIFO isn't a whole number of 14-byte frames, so after the first overflow (21 Dec, ~4-5 h into the garage run) every MPU column held its neighbour's value: 'temperature' 74.6 °C was really az, |a| read 0.05 g | CASE's first morning report flagged |a| 0.05 g, gyro -50 °/s, 74 °C from file 005 on; checked by hand: (74.6-36.53)x340 = 12,944 counts = az (0.791 g) | Logger now resets the FIFO on overflow (not yet deployed: needs a logger restart). Data is shifted, not lost: realign the word stream. Lesson: handle the overflow path, not just count it, and sanity-check every column (temperature range) in check_run |
| 2026-12-29 | Gave CASE a check script that loads the whole run into memory, and put a multi-hour copy inside its job. CASE pushed no report for 5 days, and nothing told Harrison | Harrison asked how it was going; the repo had no reports after 23 Dec | Script streams, copy moved to a timer. Lesson: test with data the size it will really see, and have something outside the agent notice when the agent goes quiet |
| 2026-12-30 | Told Harrison that a red light with no green meant the Pi had probably crashed, so he restarted it. It was still recording; only its Wi-Fi had died | The previous boot's journal: the logger was writing until the restart | Little lost (under a second or two of data plus a minute's gap). Lesson: a light is weak evidence; try Ethernet before restarting something that may be recording |
| 2026-12-24 to 2027-01-01 | Asked Harrison many times for a yes to fetch the FC logs, and said FC data would be "lost" when the card filled. The 29 Dec notebook entry already says the full card is expected and "Do not restart it, fetch it or format it"; I never re-read the newest entry after the first report, against rule 3. Also said temperature "accounts for" the MPU offset shifts in the 31 Dec report, with no evidence (0.001 g change) | CASE re-read the notebook on 1 Jan while checking the run end date | Stopped asking about the FC fetch. Lesson: re-read the newest notebook entry before every alert, and do not state a cause the numbers don't support |
| 2027-01-02 | The copy script used rsync's append mode for every file. `meta.json` is rewritten when a run stops, so the copy became half old text and half new. My checksum check covered only the CSV files and missed it | CASE's 2 Jan report: "meta.json of the run is malformed" | The script now copies meta.json whole. The original on the Pi was fine. Lesson: append mode only suits files that only grow; check every file, not just the big ones |
| 2027-01-02 | My first Allan code filled gaps with zero before removing the mean, so each gap looked like a jump of a whole g. Long averaging times came out up to 30 times too high | The short and long passes disagreed where they overlap | Gaps are filled after removing the mean. The gap test now has a large offset in it, and fails on the old code |
| 2027-01-02 | Did not remove the LSM6DSOX gyro's first second after each start, when it reads wildly. Gyro z came out 20 % too high | Same overlap check | First 2 s after each start are dropped |
| 2027-01-02 | Told Harrison every FC log copy matched its source. The source of that check was the first copy, which was already damaged, and about a third of the FC data was missing from two logs | LOG00013 kept only 17 % of its samples when decoded; its clock was found to repeat | Logs read again straight from the card. Lesson: a checksum proves two copies match, not that either is right. Check the content too, such as a clock that only moves forward |
