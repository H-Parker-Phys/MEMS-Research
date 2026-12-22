# Tilt-calibration cube

Source: `tilt_jig.py` (build123d). Outputs: `tilt_jig.3mf` (Bambu Studio project: box + lid, PLA, 4 walls; sliced 2 h 36 m, 132 g), `tilt_jig.stl`, `tilt_jig.step`.

## What it does

An 84 mm cube whose six outer faces set the calibration orientations. The flight controller
(Matek F405-OSD), the LSM6DSOX and the GY-521 screw to the floor deck inside. Rest the cube on each
face in turn and every accelerometer axis sees +1 g and −1 g:

    offset_i = (f_i(+g) + f_i(−g)) / 2
    scale_i  = (f_i(+g) − f_i(−g)) / (2 g)

The same cube doubles as the mount for the overnight static run: all three devices sit on one
rigid deck, and the enclosure low-pass filters air-temperature fluctuations, which is worth
noting when you interpret the bias-against-temperature data.

## Print

- PLA, 0.20 mm Standard, P1S, textured PEI. Box floor down, lid outer face down (as on the plate).
- No supports: the cable hole is a teardrop, and the counterbores open onto the bed.
- 4+ walls recommended, since the outer faces are the reference surfaces.

## Hardware

| What | Screws |
|---|---|
| Lid → box | 3 × M3 × 10–12 socket head, self-tapping into the corner columns |
| F405-OSD → deck | 4 × M3 × 8–10 (or your FPV stack screws + 6 mm standoffs already modelled) |
| LSM6DSOX → deck | 4 × M2 × 6 self-tapping |
| GY-521 → deck | 2 × M2 × 6 self-tapping (Ø3 board holes give ±0.5 mm slack) |

Mount the FC with its **USB port facing +Y** (towards the GY-521 side; about 30 mm free there).
On −X and −Y it is only about 2 mm from the walls, too close for a plug.

Solder the breakout headers with the **long pins pointing up**, so female jumpers plug in from
above. Route the jumpers and the FC's USB cable out through the bevelled edge.

## Assumptions to check when the boards arrive (marked VERIFY in the script)

- LSM6DSOX: WRONG as printed. The real board has 2 holes (20.32 mm apart) plus a 9-pin header; cut off the standoff under VIN (see assembly guide). Rev B should use 2 screw standoffs + 1 support.
- GY-521 outline ~21 × 16 mm, two holes 15.5 mm apart on the edge opposite the header. Clones vary.
  If they don't line up, one M2 screw plus a dab of hot glue is fine for static work.
- F405-OSD on the standard 30.5 mm pattern (published spec).

## Error budget (why an FDM cube is good enough)

- **Face-to-axis misalignment:** with FDM squareness of ~0.2–0.3 mm over 84 mm, each face is
  within about 3 mrad of its ideal orientation. That puts sin θ ≈ 3 mg of g into the cross axes,
  which shows up as cross-axis terms in the calibration, but the on-axis reading is cos θ:
  1 − cos(3 mrad) ≈ 5 × 10⁻⁶, which is negligible for scale and offset.
- **Table tilt:** a surface 1° off level gives 1 − cos(17 mrad) ≈ 1.5 × 10⁻⁴ (150 ppm) on the
  axis along g. Level the surface with a bubble level, and record what you used in NOTEBOOK.md.
- **Local g:** use a cited value for Bristol in the analysis, not 9.81 by default.
