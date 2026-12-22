"""Illustrated assembly guide for the tilt cube (Workstream A), rendered from the real model.

Run:  .venv/bin/python hardware/assembly/build_manual.py
Out:  hardware/assembly/index.html + hardware/assembly/web/*.webp

Board geometry:
  * LSM6DSOX: from Adafruit's own PCB file (Adafruit_LSM6DSOX.brd, github.com/adafruit/Adafruit-LSM6DSOX-PCB):
    25.4 x 17.78 mm, two 2.5 mm holes at (2.54, 15.24) and (22.86, 15.24), 9-pin header at y = 2.54
    (VIN, 3Vo, GND, SCL, SDA, DO, CS, INT1, INT2).
  * GY-521: typical clone dimensions, NOT measured (see VERIFY in tilt_jig.py).
Boards and screws are simple stand-ins drawn for the guide, not models of every component.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))                                         # tilt_jig.py
sys.path.insert(0, str(Path.home() / "Documents/Personal/3D Models/tools"))  # mechkit (local)

import tilt_jig as J
from build123d import *
from mechkit import manual

PCB_T = 1.6
HDR_PLASTIC = 2.5     # header spacer height
PIN_UP = 6.0          # long pin above the spacer
PIN_DOWN = 1.5        # short end below the board
PIN = 0.64

# ---- where things sit in the cube --------------------------------------------------------
LSM_Z = J.FLOOR + J.LSM_STANDOFF_H            # underside of the LSM board
GY_Z = J.FLOOR + J.GY_STANDOFF_H
LSM_C = J.LSM_CENTRE
GY_C = J.GY_CENTRE

# LSM sits rotated 180 deg: its two holes towards the front wall (-Y), header towards the middle.
LSM_HOLES = [(LSM_C[0] - 10.16, LSM_C[1] - 6.35), (LSM_C[0] + 10.16, LSM_C[1] - 6.35)]
LSM_SUPPORT = (LSM_C[0] - 10.16, LSM_C[1] + 6.35)     # sits under the unused INT2 hole
LSM_CUT = (LSM_C[0] + 10.16, LSM_C[1] + 6.35)         # under VIN: this standoff gets cut off
LSM_PIN_NAMES = ["VIN", "3Vo", "GND", "SCL", "SDA"]   # soldered pins only (of 9)

GY_HOLES = [(GY_C[0] - J.GY_HOLES_DX / 2, GY_C[1] + J.GY_BOARD[1] / 2 - J.GY_HOLE_INSET),
            (GY_C[0] + J.GY_HOLES_DX / 2, GY_C[1] + J.GY_BOARD[1] / 2 - J.GY_HOLE_INSET)]
GY_PIN_Y = -J.GY_BOARD[1] / 2 + 1.3                  # header row, board-local
GY_PIN_NAMES = ["VCC", "GND", "SCL", "SDA"]           # soldered pins only (of 8)


def header(n, z_top):
    """A cut header strip, long pins up, plastic sitting on a board whose top is at z_top."""
    with BuildPart() as h:
        with Locations((0, 0, z_top)):
            Box(n * 2.54, 2.5, HDR_PLASTIC, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for i in range(n):
            x = (i - (n - 1) / 2) * 2.54
            with Locations((x, 0, z_top - PCB_T - PIN_DOWN)):
                Box(PIN, PIN, PIN_DOWN + PCB_T + HDR_PLASTIC + PIN_UP,
                    align=(Align.CENTER, Align.CENTER, Align.MIN))
    return h.part


def lsm_board():
    """Board-local, origin at the board centre, board underside at z = 0 (Adafruit layout)."""
    with BuildPart() as b:
        with BuildSketch():
            RectangleRounded(25.4, 17.78, 2.54)
            with Locations(*[(x - 12.7, 15.24 - 8.89) for x in (2.54, 22.86)]):
                Circle(1.25, mode=Mode.SUBTRACT)
        extrude(amount=PCB_T)
        with Locations((0, 0, PCB_T)):
            Box(2.5, 3.0, 0.9, align=(Align.CENTER, Align.CENTER, Align.MIN))         # the IMU
        for x in (2.54 - 12.7, 22.86 - 12.7):                                          # STEMMA QT
            with Locations((x, 0, PCB_T)):
                Box(4.3, 6.0, 3.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return b.part


def lsm_pins():
    return header(5, PCB_T).translate((2.54 + 2 * 2.54 - 12.7, 2.54 - 8.89, 0))      # pins 1-5


def gy_board():
    w, h = J.GY_BOARD
    with BuildPart() as b:
        Box(w, h, PCB_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations(*[(x, h / 2 - J.GY_HOLE_INSET) for x in (-J.GY_HOLES_DX / 2, J.GY_HOLES_DX / 2)]):
            Cylinder(1.5, PCB_T * 3, mode=Mode.SUBTRACT)
        with Locations((0, 1.0, PCB_T)):
            Box(4.0, 4.0, 0.9, align=(Align.CENTER, Align.CENTER, Align.MIN))         # MPU-6050
    return b.part


def gy_pins():
    return header(4, PCB_T).translate((-8.89 + 1.5 * 2.54, GY_PIN_Y, 0))              # pins 1-4


def screw(shank_d, head_d, head_h, length):
    """Head on top; the head's underside at z = 0, shank pointing down."""
    s = Cylinder(shank_d / 2, length, align=(Align.CENTER, Align.CENTER, Align.MAX))
    hd = Cylinder(head_d / 2, head_h, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return s + hd


def placed(part, xy, z, rot=0):
    return part.rotate(Axis.Z, rot).translate((xy[0], xy[1], z))


def fc_board():
    """Matek F405-OSD stand-in: 36 x 36 mm, M3 holes on 30.5 mm, micro-USB on the +Y edge."""
    p = J.FC_PITCH / 2
    with BuildPart() as b:
        with BuildSketch():
            RectangleRounded(36.0, 36.0, 3.0)
            with Locations(*[(x, y) for x in (-p, p) for y in (-p, p)]):
                Circle(1.6, mode=Mode.SUBTRACT)
        extrude(amount=PCB_T)
        with Locations((0, 0, PCB_T)):
            Box(7.0, 7.0, 1.2, align=(Align.CENTER, Align.CENTER, Align.MIN))         # MCU
        with Locations((0, 18.0 - 2.5, PCB_T)):
            Box(8.0, 5.5, 3.0, align=(Align.CENTER, Align.CENTER, Align.MIN))         # micro-USB
    return b.part


FC_Z = J.FLOOR + J.FC_STANDOFF_H
FC_HOLES = [(J.FC_CENTRE[0] + dx, J.FC_CENTRE[1] + dy)
            for dx in (-J.FC_PITCH / 2, J.FC_PITCH / 2) for dy in (-J.FC_PITCH / 2, J.FC_PITCH / 2)]
lsm_top = LSM_Z + PCB_T
gy_top = GY_Z + PCB_T
m2 = screw(2.0, 3.8, 2.0, 6.0)
m3 = screw(3.0, 5.5, 3.0, 10.0)
lid_seat = J.L - J.M3_HEAD_DEPTH

cut_stub = Cylinder(J.LSM_STANDOFF_D / 2 + 0.15, J.LSM_STANDOFF_H,
                    align=(Align.CENTER, Align.CENTER, Align.MIN)).translate((*LSM_CUT, J.FLOOR))
parts = {
    "box_printed": J.box.part,              # as printed: part card and floor map
    "box": J.box.part - cut_stub,           # steps: X already cut (drawn red in the cut step)
    "cut": cut_stub,
    "lsm_bench": lsm_board(),               # the soldering steps, drawn on their own
    "lsm_bench_pins": lsm_pins(),
    "gy_bench": gy_board(),
    "gy_bench_pins": gy_pins(),
    "lsm": placed(lsm_board(), LSM_C, LSM_Z, rot=180) + placed(lsm_pins(), LSM_C, LSM_Z, rot=180),
    "lsm_screws": Compound([placed(m2, xy, lsm_top) for xy in LSM_HOLES]),
    "gy": placed(gy_board(), GY_C, GY_Z) + placed(gy_pins(), GY_C, GY_Z),
    "gy_screws": Compound([placed(m2, xy, gy_top) for xy in GY_HOLES]),
    "fc": placed(fc_board(), J.FC_CENTRE, FC_Z),
    "fc_screws": Compound([placed(m3, xy, FC_Z + PCB_T) for xy in FC_HOLES]),
    "lid": J.lid.part,
    "lid_screws": Compound([placed(m3, xy, lid_seat) for xy in J.COLUMNS]),
}
colours = {"box_printed": "#d9d9d9", "box": "#d9d9d9", "cut": "#d6281b", "lsm_bench": "#4a4f57", "gy_bench": "#2f6fd0",
           "lsm_bench_pins": "#c9a227", "gy_bench_pins": "#c9a227", "lsm": "#4a4f57", "lsm_screws": "#8d939c", "gy": "#2f6fd0", "gy_screws": "#8d939c",
           "fc": "#6b7280", "fc_screws": "#8d939c",
           "lid": "#d9d9d9", "lid_screws": "#8d939c"}
BENCH = ["box_printed", "lsm_bench", "lsm_bench_pins", "gy_bench", "gy_bench_pins", "cut"]  # never faded in later steps

# ---- wiring tables and the header picture --------------------------------------------------
WIRES = [  # board, board pin, Pi physical pin, Pi name, suggested colour (name, hex)
    ("LSM6DSOX", "VIN", 1, "3.3 V", ("red", "#d6281b")),
    ("LSM6DSOX", "SDA", 3, "GPIO 2 (SDA, I2C bus 1)", ("blue", "#2f6fd0")),
    ("LSM6DSOX", "SCL", 5, "GPIO 3 (SCL, I2C bus 1)", ("yellow", "#e0b000")),
    ("LSM6DSOX", "GND", 6, "Ground", ("brown", "#7b4a2a")),
    ("GY-521", "SDA", 16, "GPIO 23 (SDA, I2C bus 3)", ("green", "#2e9e4f")),
    ("GY-521", "VCC", 17, "3.3 V", ("orange", "#ef7d18")),
    ("GY-521", "SCL", 18, "GPIO 24 (SCL, I2C bus 3)", ("white", "#f4f4f4")),
    ("GY-521", "GND", 20, "Ground", ("purple", "#7e3fb0")),
]


def header_svg():
    """The Pi's 40-pin header in the usual pinout-diagram layout (odd pins left, pin 1 top)."""
    used = {p: (b, bp, c) for b, bp, p, _, c in WIRES}
    W, top, dy, xo, xe = 620, 46, 21, 280, 318
    s = [f'<svg viewBox="0 0 {W} {top + 20 * dy + 30}" role="img" aria-label="Raspberry Pi header wiring" '
         'style="width:100%;height:auto;background:#fff;border:1px solid #d9d5cd;border-radius:10px">',
         '<style>text{font:13px "JetBrains Mono",Menlo,monospace;fill:#1d2127}.m{fill:#8a8f96}</style>',
         f'<text x="{(xo + xe) / 2}" y="22" text-anchor="middle" style="font-weight:700">Pi 3B GPIO header</text>',
         f'<rect x="{xo - 14}" y="{top - 14}" width="{xe - xo + 28}" height="{20 * dy + 6}" rx="6" fill="#2b2d31"/>']
    for pin in range(1, 41):
        row, odd = (pin - 1) // 2, pin % 2 == 1
        x, y = (xo if odd else xe), top + row * dy
        if pin in used:
            b, bp, (cname, hexc) = used[pin]
            s.append(f'<circle cx="{x}" cy="{y}" r="8" fill="{hexc}" stroke="#fff" stroke-width="2"/>')
            tx, anchor = (x - 26, "end") if odd else (x + 26, "start")
            s.append(f'<text x="{tx}" y="{y + 4}" text-anchor="{anchor}"><tspan style="font-weight:700">{pin}</tspan>'
                     f'  {b} {bp} <tspan class="m">({cname})</tspan></text>')
        elif pin in (2, 4):
            s.append(f'<circle cx="{x}" cy="{y}" r="6" fill="#fff" stroke="#d6281b" stroke-width="2.5"/>')
            s.append(f'<text x="{x + 26}" y="{y + 4}" style="fill:#d6281b;font-weight:700">{pin}  5 V: never use</text>')
        else:
            s.append(f'<circle cx="{x}" cy="{y}" r="4" fill="#9aa0a8"/>')
    s.append(f'<text x="{xo - 26}" y="{top - 22}" text-anchor="end" class="m">pin 1 ▸ square pad</text>')
    s.append("</svg>")
    return "".join(s)


def wire_table():
    rows = "".join(f"<tr><td>{b}</td><td class='mono'>{bp}</td><td class='num'><b>{p}</b></td><td>{n}</td>"
                   f"<td><span style='display:inline-block;width:12px;height:12px;border-radius:50%;"
                   f"background:{c[1]};border:1px solid #888;vertical-align:middle'></span> {c[0]}</td></tr>"
                   for b, bp, p, n, c in WIRES)
    return ("<div class='table-scroll'><table><thead><tr><th>Board</th><th>Board pin</th><th>Pi pin</th>"
            f"<th>Pi function</th><th>Jumper</th></tr></thead><tbody>{rows}</tbody></table></div>")


# ---- the manual ------------------------------------------------------------------------------
m = manual.Manual(
    "Tilt cube: assembly guide",
    parts, colours, HERE,
    eyebrow="Photonic MEMS · Workstream A",
    lede=("Two IMU breakouts and the flight controller go into the printed cube. The breakouts wire to the "
          "Raspberry Pi with eight jumpers, the flight controller with one USB cable. About an hour, most of "
          "it soldering."),
    note=("<b>Before you start:</b> the LSM6DSOX has only two mounting holes, not the four the cube was "
          "printed for. Step 3 cuts off the one standoff that sits under its VIN pin. Nothing needs reprinting."),
    parts_intro="Boards and screws are drawn as simple stand-ins; check the pin names printed on your boards.",
    maps_intro="The floor of the box from above, front (−Y) at the bottom.",
    footer=("Rendered from hardware/tilt_jig.py with build_manual.py. LSM6DSOX geometry from Adafruit's PCB "
            "file; GY-521 geometry is typical, not measured."),
)

m.holes([
    ("A", "LSM6DSOX mounting holes", "M2 × 6", "LSM6DSOX into its two front standoffs", "—", "4"),
    ("S", "LSM6DSOX support (no screw)", "—", "sits under the unused INT2 hole", "—", "4"),
    ("X", "standoff under LSM6DSOX VIN", "—", "cut off flush with the floor", "—", "3"),
    ("B", "GY-521 mounting holes", "M2 × 6", "GY-521 into its two back standoffs", "—", "5"),
    ("C", "lid screw columns", "M3 × 10", "lid into the three corner columns", "—", "11"),
    ("F", "flight-controller standoffs", "M3 × 10", "Matek F405-OSD, no rubber grommets", "—", "6"),
])

for name, group, desc in [("box_printed", "Printed", "The cube body. The cable hole is in the bevelled corner"),
                          ("lid", "Printed", "Three counterbored screw holes"),
                          ("lsm", "Boards", "Adafruit LSM6DSOX: black, two holes, 9-pin edge"),
                          ("gy", "Boards", "GY-521 (MPU-6050): blue, two holes, 8-pin edge")]:
    m.identify(name, group, desc, label={"box_printed": "Box", "lid": "Lid", "lsm": "LSM6DSOX", "gy": "GY-521"}[name])

z = J.FLOOR + J.LSM_STANDOFF_H
fc = J.FC_PITCH / 2
m.hole_map("box_floor", "box_printed", "top", [
    ((*LSM_HOLES[0], z), "A"), ((*LSM_HOLES[1], z), "A"), ((*LSM_SUPPORT, z), "S"), ((*LSM_CUT, z), "X  cut"),
    ((*GY_HOLES[0], z), "B"), ((*GY_HOLES[1], z), "B"),
    *[((x, y, J.BOX_H), "C") for x, y in J.COLUMNS],
    ((J.FC_CENTRE[0] - fc, J.FC_CENTRE[1] - fc, J.FLOOR + J.FC_STANDOFF_H), "F"),
], "<b>Box floor.</b> A and S carry the LSM6DSOX, B the GY-521. X is cut off in step 3. "
   "The four F standoffs are for the flight controller later.", zoom=1.25)

V_IN = (-90, 82)   # from the front, nearly straight down, so the walls don't hide the floor
PIN_TIP = PCB_T + HDR_PLASTIC + PIN_UP

m.section("boards", "1 · Prepare the boards", "Solder header pins so the long ends point up, ready for jumpers.")
m.step("Solder the LSM6DSOX header", ["lsm_bench", "lsm_bench_pins"], [
    ((-10.16, -6.35, PIN_TIP + 8), "VIN end · long pins UP"), ((0, 2.5, PCB_T + 0.9), "chip side UP")],
    "<ol><li>Snap a <b>5-pin</b> piece off the header strip that came with the board.</li>"
    "<li>It goes in from the <b>chip side</b>, short ends through the board, so the black spacer sits on "
    "the chip side and the long pins point up (as drawn).</li>"
    "<li>Holes: <b>VIN, 3Vo, GND, SCL, SDA</b>, the first five on the long edge, starting at VIN.</li>"
    "<li>To hold it while soldering: push the long pins into the breadboard and lay the board on the spacer, "
    "chip side down. Solder the five short ends from above. Tack one, check the board is flat, then do "
    "the rest.</li></ol>",
    view=(-70, 35), zoom=0.95, lift={"lsm_bench_pins": 8},
    note="Leave the other four holes (DO, CS, I1, I2) empty. The I2 hole later rests on a standoff, and a "
         "solder blob there would tilt the board.")
m.step("Solder the GY-521 header", ["gy_bench", "gy_bench_pins"], [
    ((-8.89, GY_PIN_Y, PIN_TIP + 8), "VCC end · long pins UP")],
    "<ol><li>Snap a <b>4-pin</b> piece off the GY-521's header strip.</li>"
    "<li>Same way round: in from the chip side, long pins up.</li>"
    "<li>Holes: <b>VCC, GND, SCL, SDA</b>, the first four on the pin edge.</li></ol>",
    view=(-70, 35), zoom=0.95, lift={"gy_bench_pins": 8}, hide=["lsm_bench", "lsm_bench_pins"])

m.section("box", "2 · Prepare the box")
m.step("Cut off standoff X", ["box", "cut"], [
    ((*LSM_CUT, z), "X  cut off"), ((*LSM_SUPPORT, z), "S  keep"),
    ((*LSM_HOLES[0], z), "A"), ((*LSM_HOLES[1], z), "A")],
    "<p>The red standoff (X) sits exactly under the LSM6DSOX's VIN pin. Cut it off <b>flush with the floor</b> "
    "with flush cutters or a craft knife, cutting away from your hand.</p>"
    "<p>Keep S and the two A standoffs: the board screws to A and rests on S.</p>",
    view=V_IN, zoom=2.0, focus=(LSM_C[0], LSM_C[1], 6), hide=BENCH)

m.section("mount", "3 · Mount the boards")
m.step("Screw in the LSM6DSOX", ["lsm", "lsm_screws"],
       [((*LSM_HOLES[0], lsm_top + 16.2), "A  M2×6"), ((*LSM_HOLES[1], lsm_top + 16.2), "A  M2×6")],
       "<ol><li>Pins towards the <b>middle of the box</b>, mounting holes towards the front wall.</li>"
       "<li>Two M2 × 6 screws through holes A. Snug, not tight: they cut their own thread in the plastic.</li>"
       "<li>Check the board sits flat on three points: the two screws and standoff S under the empty I2 hole.</li></ol>",
       view=(-70, 48), zoom=2.0, focus=(LSM_C[0], LSM_C[1], 8), hide=BENCH,
       lift={"lsm": 6, "lsm_screws": 14})
m.step("Screw in the GY-521", ["gy", "gy_screws"],
       [((*GY_HOLES[0], gy_top + 16.2), "B  M2×6"), ((*GY_HOLES[1], gy_top + 16.2), "B  M2×6")],
       "<ol><li>Pins towards the <b>front</b>. The pin edge rests on the printed rib.</li>"
       "<li>Hold it over the two B standoffs first: the holes should land on them. M2 screws in its 3 mm "
       "holes allow about ±0.5 mm. GY-521 clones vary, so if yours doesn't line up, use one screw plus a "
       "small dab of hot glue under the board. That's fine for a static sensor.</li>"
       "<li>Two M2 × 6 screws through holes B.</li></ol>",
       view=(-70, 48), zoom=2.0, focus=(GY_C[0], GY_C[1], 8), hide=BENCH,
       lift={"gy": 6, "gy_screws": 14})
m.step("Screw in the flight controller", ["fc", "fc_screws"],
       [((*FC_HOLES[0], FC_Z + PCB_T + 17.2), "F  M3×10"), ((*FC_HOLES[3], FC_Z + PCB_T + 17.2), "F  M3×10"),
        ((J.FC_CENTRE[0], J.FC_CENTRE[1] + 15.5, FC_Z + PCB_T + 9), "USB port to back (+Y)")],
       "<ol><li>Strip it back to the bare flight controller: no ESC or stack board underneath.</li>"
       "<li><b>Take out the rubber grommets</b> (soft mounts) if it has them. They're there to isolate motor "
       "vibration, but here the IMU must move rigidly with the cube.</li>"
       "<li>USB port towards the <b>back (+Y)</b>: that's where the plug has room. On the other two sides it "
       "is about 2 mm from the walls.</li>"
       "<li>Four M3 × 10 screws into the F standoffs. If the grommets leave the holes loose, add an M3 washer "
       "under each head.</li></ol>",
       view=(-70, 48), zoom=1.7, focus=(J.FC_CENTRE[0], J.FC_CENTRE[1], 8), hide=BENCH,
       lift={"fc": 6, "fc_screws": 14})

m.section("wire", "4 · Wire it up", "Pi switched off and unplugged for this whole section.")
m.step("Thread the jumpers through the cable hole", [], [
    ((J.h - J.BEVEL / 2, J.h - J.BEVEL / 2, J.CABLE_Z), "cable hole")],
    "<ol><li>Take <b>eight female–female jumpers</b> (about 20 cm), ideally in the colours below, and a "
    "<b>micro-USB data cable</b> for the flight controller (data, not charge-only).</li>"
    "<li>Feed the USB cable's <b>micro-USB end</b> in through the hole and plug it into the flight "
    "controller. The big USB-A end stays outside: it won't fit through.</li>"
    "<li>Push them in through the cable hole in the bevelled corner, one at a time, so the free ends stay "
    "outside for the Pi.</li>"
    "<li>Leave about 15 cm of slack outside: the cube gets turned onto all six faces later.</li></ol>",
    view=(45, 15), zoom=1.2, hide=BENCH)
m.step("Plug the jumpers onto the boards and the Pi", [], [],
       "<p>Match each colour on a board pin to the same colour on the Pi. "
       "<b>LSM6DSOX 3Vo stays empty</b> (it's an output).</p>" + wire_table() + header_svg()
       + "<ul><li><b>Pin 1</b> is the corner pin with the <b>square</b> solder pad (turn the Pi over to see it), "
         "at the end of the header furthest from the USB ports.</li>"
         "<li>Pins 2 and 4 are 5 V. Nothing goes there: 5 V on these sensors' I2C lines could damage the Pi.</li>"
         "<li>The GY-521 is on its own I2C bus (GPIO 23/24). I'll switch that bus on in the Pi's config.</li></ul>",
       picture=False)
m.step("Set up the flight controller", [], [],
       "<ol><li>Before the lid goes on, plug the flight controller's USB cable into the <b>Mac</b> and tell me.</li>"
       "<li>I'll read its firmware version and set up logging from here, over the USB connection: "
       "accelerometer and gyro to its microSD, logging without arming, nothing that can spin a motor.</li>"
       "<li>Fit the microSD card (32 GB or smaller, FAT32).</li>"
       "<li>For the overnight runs the same cable goes into a USB port on the Pi, which powers it.</li></ol>",
       picture=False)
m.step("Strain relief", [], [],
       "<p>Inside the box, tape the jumper bundle to the wall next to the cable hole with a strip of masking "
       "tape. A tug on the cable then pulls on the tape, not on the header pins.</p>", picture=False)
m.step("Fit the lid", ["lid", "lid_screws"], [((*J.COLUMNS[0], lid_seat + 33.2), "C  M3×10")],
       "<p>Lid on, three <b>M3 × 10</b> screws into the corner columns (C). Their heads sit below the surface, "
       "so the lid face stays flat. Don't overtighten: the lid is one of the six reference faces.</p>",
       view=(-115, 35), zoom=1.1, hide=BENCH,
       lift={"lid": 14, "lid_screws": 30})

m.section("finish", "5 · Finish")
f = J.h
m.step("Label the faces", [], [
    ((0, 0, J.L), "+Z  lid"), ((0, -f, J.L / 2), "−Y  front"), ((-f, 0, J.L / 2), "−X  left")],
    "<p>With a marker, write a label on each face: <b>+Z</b> (lid), <b>−Z</b> (floor), <b>−Y</b> (front), "
    "<b>+Y</b> (back), <b>−X</b> (left), <b>+X</b> (right). The bevelled edge runs between +X and +Y. "
    "These are the <i>cube's</i> axes: the tilt calibration records which face was down, and works out "
    "each sensor's own axes from the data.</p>",
    view=(-125, 28), zoom=1.0, hide=BENCH)
m.step("Power on and tell me", [], [],
       "<ol><li>Set the cube flat next to the Pi, then power the Pi on.</li>"
       "<li>Tell me it's up. Over SSH I'll enable the second I2C bus, run <code>i2cdetect</code> (expect "
       "<b>0x6A</b> on bus 1 and <b>0x68</b> on bus 3), and start the 10-minute test.</li></ol>",
       picture=False)

m.screws([("M2 × 6 (self-tapping or machine)", 4, "A, B", "IMU boards"),
          ("M3 × 10 socket head", 7, "C, F", "Lid (3) and flight controller (4)")])

HEAD = ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n')
SEARCH = ('<meta name="claude:search" content="Illustrated step-by-step assembly guide for a 3D-printed '
          'tilt-calibration cube holding two IMU sensor boards, an LSM6DSOX and a GY-521, wired to a '
          'Raspberry Pi. IKEA-style rendered drawings, a hole key, a wiring table and a GPIO header diagram.">\n')

if __name__ == "__main__":
    page = m.build()
    html = page.read_text()
    title_end = html.index("</title>") + len("</title>")
    page.write_text(HEAD + html[:title_end] + "\n" + SEARCH + html[title_end:] + "\n</html>\n")
    print(page)
