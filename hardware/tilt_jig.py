"""Six-position tilt-calibration cube for the IMUs (build123d, CadQuery family).

The cube is the reference: its six outer faces are the calibration orientations. Rest it on
each face in turn on a level surface and every accelerometer axis sees +1 g and -1 g.
For each axis:  offset = (f_up + f_down) / 2,   scale = (f_up - f_down) / (2 g).

Inside, on the floor deck:  Matek F405-OSD (30.5 mm M3 stack),  Adafruit LSM6DSOX (M2),
GY-521 / MPU-6050 (M2). Cables leave through a hole in the bevelled vertical edge, so no
cable ever lies under a resting face.

Two printed parts: the box (printed floor down) and the lid (printed outer face down).
Run:  python hardware/tilt_jig.py   ->  tilt_jig.step / tilt_jig.stl (print plate, both parts)

All dimensions in mm. Values marked VERIFY come from published board drawings or typical
listings, not from calipers: measure the real boards before trusting them.
"""
import math
import sys
from pathlib import Path

from build123d import *

# ---- cube -------------------------------------------------------------------------------
L = 84.0            # outer edge of the assembled cube
WALL = 3.0          # side walls
FLOOR = 4.0         # floor = mounting deck, kept thick so it stays flat and stiff
LID_T = 5.0         # lid thickness (box height is L - LID_T)
BOX_H = L - LID_T
EDGE_CHAMFER = 1.0  # all outer edges: stops elephant foot making a face rock
BEVEL = 14.0        # chamfer leg on the +X+Y vertical edge, where the cables leave

# ---- cable exit (horizontal hole, teardrop so it prints without supports) ---------------
CABLE_D = 14.0      # passes a micro-USB plug and Dupont housings one at a time
CABLE_Z = BOX_H / 2

# ---- lid screws (M3 self-tapping into corner columns) -----------------------------------
COLUMN = 7.0        # square corner column inside the box
M3_PILOT = 2.8      # measured on this printer: 2.6 too tight, 2.8 good
M3_CLEAR = 3.4
M3_HEAD_D = 6.2     # counterbore for an M3 socket head (5.5 mm) + clearance
M3_HEAD_DEPTH = 3.3 # head sits below the lid face, so the face stays flat
PILOT_DEPTH = 12.0

# ---- boards ------------------------------------------------------------------------------
M2_PILOT = 1.8      # M2 self-tapping (vertical holes print ~0.2 small)

FC_CENTRE = (-12.0, -12.0)  # mount with the FC USB port facing +Y (≈30 mm free there; ~2 mm to the walls on -X/-Y)
FC_PITCH = 30.5     # Matek F405-OSD: standard 30.5 x 30.5 M3 pattern
FC_STANDOFF_H = 6.0 # clears parts and solder on the FC's underside
FC_STANDOFF_D = 6.5

LSM_CENTRE = (22.5, -21.0)
LSM_HOLES_DX = 20.32  # VERIFY: Adafruit 1.0" x 0.7" board, holes 0.1" in from each corner
LSM_HOLES_DY = 12.70
LSM_STANDOFF_H = 4.0  # clears the header solder joints under the board
LSM_STANDOFF_D = 4.5

GY_CENTRE = (22.0, 6.0)  # board centre, header row towards -Y
GY_BOARD = (21.0, 16.0)  # VERIFY: GY-521 clones vary (~20.3-21.2 x 15.6-16.4)
GY_HOLES_DX = 15.5       # VERIFY: 2 x Ø3 holes on the edge opposite the header.
GY_HOLE_INSET = 2.5      # An M2 screw in a Ø3 hole tolerates ±0.5 mm of mismatch.
GY_STANDOFF_H = 4.0
GY_STANDOFF_D = 4.5
GY_REST_W = 2.0          # rib under the header side, so the board isn't cantilevered

PLATE_GAP = 10.0         # spacing between box and lid on the print plate

h = L / 2


def outline():
    """Square of side L with the +X+Y corner bevelled."""
    return [(-h, -h), (h, -h), (h, h - BEVEL), (h - BEVEL, h), (-h, h)]


# Lid screw columns: three corners (the fourth corner is the bevel).
c = h - WALL - COLUMN / 2
COLUMNS = [(-c, -c), (c, -c), (-c, c)]


def standoffs(centre, offsets, height, dia, pilot):
    """Cylindrical standoffs on the floor deck, each with a pilot hole from the top."""
    for dx, dy in offsets:
        x, y = centre[0] + dx, centre[1] + dy
        with Locations((x, y, FLOOR)):
            Cylinder(dia / 2, height, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((x, y, FLOOR + height)):
            Hole(pilot / 2, depth=height + FLOOR - 1.0)


with BuildPart() as box:
    with BuildSketch():
        Polygon(*outline())
    extrude(amount=BOX_H)
    chamfer(box.edges(), EDGE_CHAMFER)

    # hollow it out, leaving the floor deck
    with BuildSketch(Plane.XY.offset(FLOOR)):
        Polygon(*outline())
        offset(amount=-WALL, kind=Kind.INTERSECTION, mode=Mode.REPLACE)
    extrude(amount=BOX_H, mode=Mode.SUBTRACT)

    # corner columns for the lid screws
    for x, y in COLUMNS:
        with Locations((x, y, FLOOR)):
            Box(COLUMN, COLUMN, BOX_H - FLOOR, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((x, y, BOX_H)):
            Hole(M3_PILOT / 2, depth=PILOT_DEPTH)

    # flight controller
    p = FC_PITCH / 2
    standoffs(FC_CENTRE, [(-p, -p), (p, -p), (-p, p), (p, p)],
              FC_STANDOFF_H, FC_STANDOFF_D, M3_PILOT)

    # LSM6DSOX
    sx, sy = LSM_HOLES_DX / 2, LSM_HOLES_DY / 2
    standoffs(LSM_CENTRE, [(-sx, -sy), (sx, -sy), (-sx, sy), (sx, sy)],
              LSM_STANDOFF_H, LSM_STANDOFF_D, M2_PILOT)

    # GY-521: two screws on the far edge, a rest rib under the header edge
    gy_y = GY_BOARD[1] / 2 - GY_HOLE_INSET
    standoffs(GY_CENTRE, [(-GY_HOLES_DX / 2, gy_y), (GY_HOLES_DX / 2, gy_y)],
              GY_STANDOFF_H, GY_STANDOFF_D, M2_PILOT)
    with Locations((GY_CENTRE[0], GY_CENTRE[1] - GY_BOARD[1] / 2 + 4.0, FLOOR)):
        Box(GY_BOARD[0] - 4.0, GY_REST_W, GY_STANDOFF_H,
            align=(Align.CENTER, Align.CENTER, Align.MIN))

    # cable exit through the bevel face: teardrop, point up, so it bridges cleanly
    normal = Vector(1, 1, 0).normalized()
    centre = Vector(h - BEVEL / 2, h - BEVEL / 2, CABLE_Z)
    bevel_plane = Plane(origin=centre, x_dir=Vector(-1, 1, 0), z_dir=normal)
    r = CABLE_D / 2
    with BuildSketch(bevel_plane):
        Circle(r)
        Polygon((-r / math.sqrt(2), r / math.sqrt(2)), (0, r * math.sqrt(2)),
                (r / math.sqrt(2), r / math.sqrt(2)))
    extrude(amount=WALL * 4, both=True, mode=Mode.SUBTRACT)


with BuildPart() as lid:  # built in the assembled position, then flipped to print
    with BuildSketch(Plane.XY.offset(BOX_H)):
        Polygon(*outline())
    extrude(amount=LID_T)
    chamfer(lid.edges(), EDGE_CHAMFER)
    for x, y in COLUMNS:
        with Locations((x, y, L)):
            CounterBoreHole(M3_CLEAR / 2, M3_HEAD_D / 2, M3_HEAD_DEPTH, depth=LID_T)

# print plate: box floor down; lid outer face down, beside the box
lid_print = lid.part.rotate(Axis.X, 180).translate((L + PLATE_GAP, 0, L))
plate = Compound([box.part, lid_print])

if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    kit = Path.home() / "Documents/Personal/3D Models/tools"   # local preview/check tools
    if (kit / "printkit.py").exists():
        sys.path.insert(0, str(kit))
        from printkit import finish
        finish(plate, __file__)
    else:
        export_step(plate, str(here / "tilt_jig.step"))
        export_stl(plate, str(here / "tilt_jig.stl"))
        print("wrote tilt_jig.step and tilt_jig.stl")
    bb = box.part.bounding_box()
    print(f"box  {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm, "
          f"volume {box.part.volume / 1000:.1f} cm^3")
    print(f"lid  volume {lid.part.volume / 1000:.1f} cm^3")
