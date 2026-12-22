# Plan: MEMS accelerometers and optical displacement readout

Last updated 14 Dec 2026. This repo holds Workstreams A and B of
[Plan 2: Noise from MEMS to qubits](https://claude.ai/artifact/5oQKzswdkrEEu2YU8cA4iD).
Workstream C (IBM qubits) and the agent study are in that doc and get their own repos.

**Question:** what limits a real consumer MEMS accelerometer, how well can a home-built optical
interferometer read out mechanical motion, and where would a chip-scale optomechanical readout
(Zero Point Motion's approach) beat both?

**Target:** minimum shippable results, public on GitHub, by Thu 24 Dec.

| Workstream | What | Hardware status |
|---|---|---|
| **A: MEMS sensors** | Characterise real IMUs: noise, Allan deviation, tilt calibration, temperature drift | All parts in hand. Jig printed |
| **B: optical readout** | Build a Michelson interferometer, measure a cantilever with it, model an optomechanical accelerometer down to the quantum limit | Parts to order today (list below) |

**Change of plan (18 Dec): Workstream A only, finished as fast as possible.** B (bench and model)
moves to January 2027; its sections below stay as the plan for then. Workstream C (qubits) also waits
until A ships. The FC (Matek F405-OSD) goes in the cube during this assembly (decided 18 Dec), so it shares every run.

### A-only schedule (from Fri 18 Dec)

| When | You | Me |
|---|---|---|
| Day 1 | Solder headers, mount boards in the cube, wire to the Pi, `i2cdetect`. Start the logger, 10-min smoke test, then the first overnight run | Logger + systemd unit; analysis code with its sanity tests (Allan on synthetic noise, allantools cross-check) |
| Day 2 | Tilt calibration (~20 min). Leave the overnight run going | Tilt-cal and noise analysis on night 1; datasheet comparison |
| Day 3 | Stop the run after ≥ 2 nights. Setup photos | Temperature-drift fit; brief for the figures, then the figures; README + results table |
| Day 4 | Read and sign off | Fixes from your review. Publish |

---

## Workstream A: MEMS sensor characterisation

### Devices

| Device | Interface | Analysis |
|---|---|---|
| Adafruit LSM6DSOX (6-DoF) | I2C to the Pi 3B (0x6A), FIFO with hardware timestamps | Full: noise, Allan, tilt cal, temperature drift |
| GY-521 / MPU-6050 (generic, probably a clone) | Same I2C bus (0x68) | Full: the cheap, older comparison |
| Matek F405-OSD flight controller, ICM-20602 (optional) | Own blackbox to its microSD, USB power from the Pi | Noise and Allan, plus tilt cal (it sits in the cube) |

All three sit inside the tilt-cube jig (`hardware/tilt_jig.*`), so one tumble session and one
overnight run cover them all. The IMUs' own temperature sensors are the main temperature record.
The kit's DHT11 can log ambient temperature as context, but its 1 °C resolution is too coarse for
the drift fit.

### Steps

1. **Wire:** solder the headers (long pins up), mount the boards in the cube, run 3.3 V, GND, SDA and
   SCL to the Pi. Check the GY-521's SDA idles at ≤ 3.3 V with a multimeter before connecting it.
   `i2cdetect -y 1` shows 0x68 and 0x6A.
2. **Logger** (`logger/imu_logger.py`): reads both IMUs at a fixed, recorded rate (LSM6DSOX via
   FIFO), writes accel, gyro and temperature with timestamps to hourly files, and runs under systemd
   so it restarts after a crash.
3. **Smoke test, 10 min:** |a| ≈ 1 g at rest, sample rate as configured, no gaps in the timestamps.
4. **Tilt calibration:** 6 faces × ~2 min each on a levelled surface. Gives offset and scale per axis.
5. **Overnight static runs:** the cube flat on the paving slab, nightly from the first night on.
6. **FC (optional):** paste the Betaflight CLI settings I'll write, put the microSD in, place it in the
   cube, power it from a Pi USB port. I'll do the decoding.
7. **Analysis:** noise density, velocity random walk and bias instability from my own Allan deviation
   (cross-checked against allantools), the tilt-cal results, and bias against temperature. Every
   figure compared with the datasheet, and the differences explained.

---

## Workstream B: optical readout, from bench interferometer to the quantum limit

A Michelson interferometer turns mirror displacement into light intensity: one fringe is
λ/2 = 325 nm of mirror travel at 650 nm. Near mid-fringe the response is linear. That is the same
principle a photonic MEMS sensor uses to read out its proof mass, but on a bench instead of a chip.

### Bench layout

```
                      fixed mirror (on piezo disc)
                             ▲
                             │  arm 1
 laser ──► [ 50:50 BS cube ] ┼──────────► cantilever mirror   arm 2
                             │
                             ▼
                      (lens) → aperture → BPW34 photodiode → TIA → Arduino A0
```

- **Arms:** equal length to within ~1 mm. Cheap 650 nm diode modules have a short coherence length
  (roughly mm to cm, not measured), so unequal arms wash the fringes out.
- **Base:** a printed baseplate with sockets for the laser, BS cube, two kinematic mirror mounts and the
  detector, on the paving slab, on squash balls. I'll design it to fit the P1S bed.
- **Beam paths:** every stray beam ends on a printed matte-black stop.
- **Detector:** a small lens after the BS spreads the fringe pattern, so the photodiode (2.7 mm
  square) sees one fringe and not several. A printed aperture in front cuts stray light.

### Detector circuit

A transimpedance amplifier (TIA) on the 830-point breadboard: MCP6002 on 5 V from the Uno, BPW34 in
zero-bias (photovoltaic) mode with its cathode to the − input and its anode to GND, + input to GND.

- Starting values (derived, to check on the bench): R_f = 1 kΩ, C_f = 100 nF.
- At ~2 mA of photocurrent that gives ~2 V out, and a ~1.6 kHz bandwidth that doubles as an
  anti-aliasing filter for ~5 kHz Arduino sampling.
- If the signal is small, raise R_f to 10 kΩ and drop C_f to 10 nF.
- The second op-amp in the package buffers the piezo drive.

### Experiments

1. **First light and alignment:** get visible fringes on a white card, then move the photodiode in.
   Record the fringe contrast (V_max, V_min).
2. **Calibration with the piezo:** the fixed mirror is glued to a piezo disc, driven by the Arduino at a
   known frequency.
   - If the drive moves the mirror more than a fringe: count fringes against drive voltage.
   - If it moves less: use the mid-fringe slope, dV/dx = (V_max − V_min)/2 × 4π/λ, with the fringe
     swing taken from slow thermal drift.
   - Either way the result is displacement per volt.
3. **Mechanical oscillator:** a small mirror on the free end of a clamped hacksaw blade. Pluck it and
   record the ringdown: the resonance frequency and Q come from the decay. The same f₀ and Q feed the
   model.
   - Euler–Bernoulli estimate for a bare 100 mm × 12.7 mm × 0.6 mm steel blade: f₁ ≈ 49 Hz.
   - With a ~3 g mirror on the tip: ~25–30 Hz (derived, to check).
4. **Noise floor:** the displacement noise spectrum at mid-fringe, compared with the calculated
   photodiode shot noise, the amplifier noise (datasheets) and the ADC quantisation noise.
   - Expect vibration and laser noise to dominate at low frequency, and the floor to sit far above shot
     noise.
   - Explaining that gap is the result.

### Model (`model/`)

1. Proof mass as a damped harmonic oscillator: the mechanical transfer function χ(ω) from
   acceleration to displacement.
2. Thermomechanical (Brownian) noise: a_th = √(4 k_B T ω₀ / (m Q)).
3. Optical readout noise: shot noise for a cavity or interferometer readout, and radiation-pressure
   back-action, combined into acceleration noise density against frequency.
4. Parameters for a realistic chip-scale device from published papers, each opened, checked and
   linked (starting with Krause et al. 2012, arXiv:1203.5730).
5. The same model with the bench's own numbers (cantilever f₀, Q and mass; laser power; λ), so that
   it predicts the bench result.
6. Stretch goal: the standard quantum limit, optionally with QuTiP.

### The combined figure (the README's centrepiece)

Acceleration noise density against frequency on one plot:
- the measured IMU floors (LSM6DSOX, GY-521, optional ICM-20602);
- the measured interferometer floor, converted to acceleration through the cantilever's χ(ω);
- the modelled bench and chip-scale optomechanical sensors, plus the SQL.

It shows what limits each one and where an optical readout wins. I'll send a short brief before
drawing it.

---

## Sanity check for every result

| Result | Check against |
|---|---|
| Own Allan deviation | Synthetic white noise gives σ/√τ; agrees with allantools on synthetic and real data |
| IMU noise density | PSD level vs Allan τ = 1 s value (white region); datasheet figure |
| Tilt calibration | Recovered \|g\| ≈ local g in Bristol (value cited in the notebook) |
| Interferometer calibration | Fringe period = λ/2 per unit of mirror travel; piezo fringe count vs mid-fringe slope agree |
| Cantilever | Measured f₀ vs the Euler–Bernoulli estimate with tip mass |
| Bench noise floor | Above the calculated shot, amplifier and ADC noise, never below |
| Brownian floor | Analytic formula; equipartition ⟨x²⟩ = k_BT/k from the integrated PSD |
| Model parameters | Only from papers opened and linked |

---

## Shopping list for Workstream B (cheap laser chosen 14 Dec; on hold until January)

| # | Item | Qty | Notes |
|---|---|---|---|
| 1 | 650 nm 5 V laser diode module (the cheap "5 mW" one) | 2 | One spare. **Treat as Class 3R** (see Safety) |
| 2 | 50:50 **non-polarising** beamsplitter cube, 10 mm | 1 | Must say *non-polarising*: a polarising cube sends orthogonal polarisations down the arms, and they won't interfere |
| 3 | First-surface (front-surface) mirror, ~25 mm | 3 | Piezo arm, fixed spare, cantilever. A normal back-silvered mirror gives ghost reflections |
| 4 | BPW34 PIN photodiode | 2 | One spare |
| 5 | MCP6002 dual op-amp, DIP-8 | 2 | One spare. Plugs straight into the breadboard |
| 6 | Piezo disc, 27 mm, bare brass with leads (not an encased buzzer) | 2 | One spare |
| 7 | Ceramic capacitor assortment (~10 pF–1 µF) | 1 | Your kit card lists no capacitors. Needed for C_f and decoupling |
| 8 | Small convex lens, f ≈ 10–25 mm | 1 | Spreads the fringes over the photodiode. Any cheap small lens works |
| 9 | Hacksaw blade, steel | 1 | The cantilever. A 150 mm steel rule also works |
| 10 | M3 socket screws 20–30 mm + small compression springs (~5 mm OD) | 1 assortment | Kinematic mirror mounts. Skip the screws if your FPV spares include 20–30 mm ones |
| 11 | 5-minute epoxy | 1 | Mirror to piezo, mirror to blade |
| 12 | Paving slab, ~300 × 300 mm | 1 | Vibration-isolated base for both workstreams |
| 13 | Squash balls (or a bike inner tube, part-inflated) | 4 | Soft supports under the slab |
| 14 | Small G-clamp | 1 | Clamps the blade to the baseplate. Skip if you have one |

Already have: Arduino Uno, 830-point breadboard, jumpers and resistors (kit), multimeter, 3D printer,
matte black card or tape for beam stops (any will do).

**Nothing to buy for Workstream A.**

---

## Schedule (superseded 18 Dec by the A-only schedule above; kept for B in January)

| Date | A: MEMS sensors (you) | B: bench (you) | B: model and CAD (me) |
|---|---|---|---|
| Mon 14 Dec | Solder, wire, `i2cdetect`. Logger + 10-min test. Start the first overnight run | **Order the parts** | Write the logger. Start the derivations |
| Tue 15 | Tilt calibration (~20 min). FC Betaflight setup (optional) | Print the baseplate and mounts | Design the baseplate and mounts. Write the Arduino sketch |
| Wed 16 – Thu 17 | Overnight runs continue | Parts arrive. Build and test the TIA (a torch on the photodiode). Assemble and align | Model code: transfer function, Brownian, shot noise |
| Fri 18 – Sun 20 | Nightly runs | Piezo calibration, cantilever ringdown, noise-floor runs | IMU analysis, Allan and tilt cal. Bench analysis as data lands |
| Mon 21 – Tue 22 | Last night's run, temperature-drift fit | Repeat whatever is weak | Back-action and SQL. Brief, then the combined figure |
| Wed 23 – Thu 24 | Sign off results | Setup photos | README, results table, notebook. Publish |

**If time runs short, protect in this order:**
1. the A results;
2. the B model and the combined figure;
3. the B bench calibration and ringdown;
4. the B noise-floor run;
5. the FC as a third device.

---

## Safety

- **Laser:** the module is unclassified and sold as 5 mW, so treat it as **Class 3R**.
  - Keep the beam horizontal and below eye height.
  - End every beam path on a matte stop, and block reflections with the printed baffles.
  - Look at fringes only on a card, never into the beam or a reflection.
  - Take off watches and rings while aligning.
  - Unplug the laser when you leave the bench.
- **Electrical:** Pi GPIO is 3.3 V only. The IMUs run from the Pi's 3.3 V pin, and nothing from the
  5 V Arduino side connects to the Pi. The Arduino talks to the laptop or Pi over USB only.

---

## Repo layout

```
README.md  NOTEBOOK.md  PLAN.md  INVENTORY.md  requirements.txt
hardware/     tilt_jig.py + .3mf/.stl/.step, tilt_jig.md, wiring.md, photos/
logger/       imu_logger.py, imu-logger.service
fc_blackbox/  betaflight_settings.md, decode.py          (optional FC)
bench/        cad/ (baseplate, mounts, baffles), arduino/ (TIA readout + piezo drive), circuit.md
analysis/     allan.py, noise.py, tilt_cal.py, temp_drift.py, bench.py, tests/
model/        parameters.py, noise_budget.py, quantum_limit.py
docs/         derivations.md, datasheets/
data/  figures/
```
