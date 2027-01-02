# -*- coding: utf-8 -*-
"""Shapes of the rack's parts, and the rules that place them. All sizes in mm.

A part is named by its key: a tuple of its kind and the numbers it is built from, so equal parts are built once.
S is a dict of settings: cells_x, cells_y and the values in FITS. The stops have their own module, stops.py.

A rack of up to 6 cells wide has one side beam front and back. A wider one has two in a row, joined by a middle piece
on extra posts: two bays of 3 to 6 cells.
"""
import math
import Part
from . import stops
from .geometry import V, both, box, fuse, loft, one, poly_xy, poly_xz, poly_yz, rprism, rwire, steps, wire, yz_plate
from .i18n import T, language

# ------------------------------------------------------------------ constants (mm)
EPS = 1e-6
CELL = 42.0
UNIT = 7.0               # Gridfinity height unit
CELLS_X, CELLS_Y = (3, 12), (3, 5)
MAX_BAY = 6              # longest side beam, in cells. Wider racks get a middle piece
MID_SLIT = 33.7          # an object across the middle piece has to be this much slimmer than the rack is deep
MID_LONG = 110.0         # and at least this long
# cells wide: kg that one level may weigh while it is lifted, for one short object in the middle / spread over both halves
LIFT_KG = {8: (2.2, 3.5), 10: (1.6, 2.7), 12: (1.2, 2.1)}
FOOT_H = 3.0             # flat foot of beams and end pieces; the slats rest on it
BAR_H = 15.8             # height of a side beam at its ends
BAR_LOW = 12.0           # and in between
BOSS = 16.0              # corner block, square and high
BOSS_H = 16.0
SLAT_H = 7.4
SLAT_STEP = 5.0          # slots in the side beams
OBJ_Z = SLAT_H + stops.PAD     # an object rests this far above the underside of its level
LIFT = BAR_H - OBJ_Z + 0.5       # room above an object, to lift it over the front beam
FRAME_Z = 5.0            # underside of the first level above the underside of the feet
PLUG, POST_Y = 8.0, 14.0
HANDLE_H = 39.0
MIN_U, MAX_U, TEST_U = 6, 21, 7
GRID_Z = 9.0             # underside of the grid plate: just above the end pieces' arms
GRID_H = 4.65
GRID_U = 3               # bins on a grid plate may be this many units lower than their level
TOP_U = 1                # the grid on top hangs this many units into the highest level
TOP_FLOOR = 2            # its cells lie this many units above the sum of the levels, counted from the baseplate

# property, name in S, label, default, lowest, highest, step, what to do with it
FITS = [
    ("ObjectClearance", "clearance", "Room around the object, per side", 0.6, 0.2, 3.0, 0.1, ""),
    ("BeamPlay", "beam_play", "Play of the side beam in the end piece", 0.2, 0.1, 0.35, 0.05, "Larger = looser"),
    ("BeamRib", "beam_rib", "Squeeze ribs of the side beam", 0.3, 0.0, 0.4, 0.05, "Larger = wobbles less"),
    ("BeamNose", "beam_nose", "Click nose of the side beam", 1.5, 1.0, 1.6, 0.05, "Larger = grips further"),
    ("SocketHole", "socket", "Socket for post and foot", 8.5, 8.2, 9.0, 0.05, "Smaller = tighter"),
    ("PostNose", "post_nose", "Click lip of the post", 1.6, 1.2, 1.7, 0.05, "Larger = grips further"),
    ("PinSize", "pin", "Loose pin on post and foot", 7.6, 7.0, 8.0, 0.05, "Larger = tighter"),
    ("SlatTooth", "slat_tooth", "Tooth of the slat", 1.05, 0.8, 1.1, 0.05, "Deeper = sits firmer"),
    ("SlatSpring", "slat_spring", "Thickness of the slat's spring strip", 2.8, 2.0, 2.8, 0.1, "Thinner = easier to lift"),
] + stops.FITS + [
    ("HandleNose", "handle_nose", "Click nose of the handle", 1.2, 0.8, 1.25, 0.05, "Larger = firmer"),
    ("HandleRib", "handle_rib", "Squeeze ribs of the handle", 0.12, 0.0, 0.3, 0.02, "More = wobbles less"),
]


# ------------------------------------------------------------------ parts, each in its own axes
def make_foot(pin):
    """Open Gridfinity foot with a loose square pin towards its (+x, +y) corner."""
    s = fuse([loft(rwire(35.6, 35.6, 0.8, 0), rwire(37.2, 37.2, 1.6, 0.8)),
              rprism(37.2, 37.2, 1.6, 0.8, 2.6),
              loft(rwire(37.2, 37.2, 1.6, 2.6), rwire(41.5, 41.5, 3.75, 4.75)),
              rprism(41.5, 41.5, 3.75, 4.75, 5.0)])
    s = s.cut(rprism(28, 28, 5, -1, 6).cut(rprism(20, 20, 4, -2, 7, 15, 15)))
    p = 12.0
    s = s.fuse([rprism(pin, pin, 0, 4, 7, p, p),
                loft(rwire(pin, pin, 0, 7, p, p), rwire(pin - 2.8, pin - 2.8, 0, 10.5, p, p))])
    return s.removeSplitter()


def _tee(x0, yc, x1, o):
    """Outline of the T that joins beam and end piece. Its head ends at x1, o widens it."""
    x2 = -18.9 - o
    return [(x0, yc - 3 - o), (x2, yc - 3 - o), (x2, yc - 5 - o), (x1, yc - 5 - o), (x1, yc + 5 + o), (x2, yc + 5 + o),
            (x2, yc + 4.2 + o), (x0, yc + 4.2 + o)]


def _beam_joint(hy, hole, play):
    """Cuts at x < 0, y > 0 for one side beam and one post: the same in an end piece and a middle piece."""
    xf, py, px, h, yc = -21.8, hy - 9, -9.0, hole / 2, hy - 8.7
    # T-shaped slot, open at the top, with a 45 degree seat: the load pushes the beam in
    x0, x1, z = xf - 1, -15.4 + play, 4.45 + play
    low, high = _tee(x0, yc, x1, play), _tee(x0, yc, x1, play + 1)
    xm, ym = xf + 2.8 + play / 2, yc + 2.8 + play
    return [poly_xy(low, -1, 40), loft(wire(low, z), wire(high, z + 1)), poly_xy(high, z + 1, 40),
            box(xm - 3.8 - play / 2, ym - 3.2, 8.6, xm + 3.8 + play / 2, ym + 3.2, 40),
            box(xf - 0.9, hy - 28.5, -0.8, xf + 1.7, hy - 23.1, 5.2),     # room for the nose of the beam's lip
            box(px - h, py - h, -1, px + h, py + h, 40),                  # post hole with a wide mouth
            loft(rwire(hole + 2.4, hole + 2.4, 0, 0, px, py), rwire(hole, hole, 0, 1.2, px, py)),
            box(px - h, py + h - 1.5, BOSS_H - 8.6, px + h, py + h + 1.5, BOSS_H - 5.2),     # pocket for the post's lip
            Part.makeCylinder(1.8, 20, V(px, py, BOSS_H - 6.9), V(0, 1, 0))]                 # hole for a 3 mm hex key


def make_end(cy, hole, play):
    """End piece: the same for every width. x = 0 is the outer edge of the last cell, the frame is at x < 0."""
    hy = cy * CELL / 2
    ex, ey, grip_y, xf, f = -0.25, hy - 0.25, hy - 21, -21.8, FOOT_H
    half = [box(xf, hy - 29.6, 0, xf + 13.8, hy - 14.6, f),               # strip, wider near the corner
            box(ex - BOSS, ey - BOSS, 0, ex, ey, BOSS_H),                 # corner block for the posts
            box(xf, ey - 16.5, 0, xf + 8, ey, 8.8),                       # arm that holds the side beam
            box(xf, ey - 4.9, 0, xf + 8, ey, BAR_H),                      # outer wall in line with the beam
            box(xf, hy - 29.6, 0, xf + 5.2, hy - 15.6, 8),                # the beam's nose hooks under this
            box(ex - BOSS, grip_y, 0, ex, grip_y + 8, 12.5)]              # shoulder for the handle
    s = fuse([box(ex - 9, -ey, 0, ex, ey, f)] + both(half, "y"))
    s = s.common(rprism(80, 2 * ey, 3.75, -1, 40, ex - 40, 0))
    # undercuts for the handle's toes; 45 degrees prints without support
    hook = poly_yz([(grip_y - 1, f), (grip_y + 4.35, f), (grip_y + 4.35, f + 1.75), (grip_y + 1.35, f + 4.75),
                    (grip_y - 1, f + 10.7)], ex - 14.5, ex + 1)
    pocket = box(ex - 7.3, -8.5, f - 0.9, ex - 3.2, 8.5, f + 1)           # for the handle's nose
    return s.cut(both([hook] + _beam_joint(hy, hole, play), "y") + [pocket]).removeSplitter()


def make_mid(cy, hole, play):
    """Middle piece: joins two side beams front and back, on two extra posts. NEW: never printed.
    x = 0 is the line between two cells; each quarter has the beam joint and post hole of an end piece."""
    hy = cy * CELL / 2
    ey, xf = hy - 0.25, -21.8
    half = [box(xf, hy - 29.6, 0, -xf, hy - 14.6, FOOT_H),                # strip, wider near the beams
            box(play - 15.4, ey - 16, 0, 15.4 - play, ey, BOSS_H),        # block for two posts
            box(xf, ey - 16.5, 0, -xf, ey, 8.8), box(xf, ey - 4.9, 0, -xf, ey, BAR_H)]
    half += both([box(xf, hy - 29.6, 0, xf + 5.2, hy - 15.6, 8)], "x")
    s = fuse([box(-8, 10 - ey, 0, 8, ey - 10, FOOT_H), box(-2.5, 14 - hy, 0, 2.5, hy - 14, SLAT_H)] + both(half, "y"))
    return s.cut(both(both(_beam_joint(hy, hole, play), "x"), "y")).removeSplitter()


def make_beam(cx, nose, rib, rest=True):
    """Side beam. y = 0 is the outer edge of the frame's cells, the frame is at y < 0.
    rest: a low curved rest behind each lip, so it can't be folded over. It takes the room of a slat in the last slot."""
    hx = cx * CELL / 2
    xb, ey, f = hx - 22, -0.25, FOOT_H
    # the bar keeps its full height at the ends, where it meets the end pieces
    z, a = BAR_LOW, xb - 4
    b = a - (BAR_H - z)
    s = fuse([poly_xz([(-xb, 0), (xb, 0), (xb, BAR_H), (a, BAR_H), (b, z), (-b, z), (-a, BAR_H), (-xb, BAR_H)], ey - 4.9, ey),
              box(-xb, ey - 14, 0, xb, ey, 1.6), box(-xb, -14.25, 0, xb, -8.2, f),        # thin floor, and what the slats rest on
              poly_yz([(-4.9, 4.65), (-7.4, 7.15), (-7.4, 8.2), (-4.9, 8.2)], -xb, xb)])     # ledge over the slats' ends
    n = int(math.floor((hx - 30.9) / SLAT_STEP + EPS))
    slot = [(-2, f + 0.1), (-1.62, f - 0.3), (-1.62, f - 1.2), (1.62, f - 1.2), (1.62, f - 0.3), (2, f + 0.1)]
    s = s.cut([poly_xz([(u + x, z) for x, z in slot], -12.3, -8.2) for u in steps(n, SLAT_STEP)])

    def at(pts):
        return [(hx + x, y) for x, y in pts]

    yc, x0, x1 = -8.7, -23.0, -15.4
    low, high = at(_tee(x0, yc, x1, 0)), at(_tee(x0, yc, x1, 1))
    end = [box(xb - 2.4, ey - 14.25, 0, xb, ey, 8.8),
           poly_xy(low, 0, 4.5), loft(wire(low, 4.5), wire(high, 5.5)), poly_xy(high, 5.5, 8.8),
           box(hx - 23, yc + 3.55, 8.7, hx - 15.4, yc + 6, BAR_H)]
    if rib > 0.01:                                                        # thin ridges that squeeze in the slot
        ribs = [[(-18.8, yc + 4.25), (-18.9 - rib, yc + 4.6), (-18.8, yc + 4.95)],
                [(-18.8, yc - 3.6), (-18.9 - rib, yc - 4), (-18.8, yc - 4.4)],
                [(-17.4, yc + 4.9), (-17, yc + 5 + rib), (-16.6, yc + 4.9)],
                [(-17.4, yc - 4.9), (-17, yc - 5 - rib), (-16.6, yc - 4.9)]]
        end += [poly_xy(at(r), 1.2, 3.7) for r in ribs]
    # springy lip; pull its free tip toward the middle of the frame and the nose comes out
    end.append(poly_xy([(xb - 2.3, -13), (xb - 1.4, -15.6), (xb - 1.4, -33.2), (xb - 0.1, -33.2), (xb - 0.1, -13)], 0, 7))
    end.append(poly_xz([(xb - 0.4, 5), (xb - 0.1 + nose, 5), (xb - 0.1 + nose, 4), (xb - 0.1, 0.8), (xb - 0.4, 0.8)],
                       -28, -23.6))
    if rest:      # it follows the bend of the lip, 0.35 mm beyond the point where the nose is free
        g = xb - 1.4
        curve = [(3.55, -30), (2.9, -28), (2.3, -26), (1.75, -24), (1.27, -22), (0.88, -20), (0.6, -18), (1, -15.6), (1, -13)]
        end.append(poly_xy([(xb - 6.4, -13), (xb - 6.4, -30)] + [(g - a, y) for a, y in curve], 0, f))
    return s.fuse(both(end, "x")).removeSplitter()


def make_slat(cy, tooth, spring):
    """Slat along Y for the right half; the left one is turned half a turn. Its heel points to the middle of the frame."""
    hy = cy * CELL / 2
    w, f, top, yb = stops.SLAT_W / 2, FOOT_H, SLAT_H, hy - 7.9
    zt, y_in, y_end, root = f + 0.1, hy - 14.6, hy - 5.35, hy - 21.6
    s = box(-w, -yb, 0, w, yb, top)
    end = poly_yz([(y_in - 5, -0.5), (y_in, zt), (hy, zt), (hy, -0.5)], -w - 1, w + 1)
    groove = box(w - 1.2, 9.6 - hy, -1, w + 1.8, hy - 9.6, top - stops.FLANGE)     # the stops' hooks slide in here
    entry = box(5.35, -8.2, -1, 8.35, 8.2, top + 1)                       # a stop drops over the narrow middle
    s = s.cut(both([end], "y") + both([groove, entry], "x"))
    # full-width hooks under the beams' ledges
    room = [(hy - 9.15, top + 0.1), (hy - 9.15, top), (hy - 7.7, top - 1.45), (hy - 7.7, top + 0.1)]
    s = s.cut(both([poly_yz(room, 2.2, w + 1)], "y"))
    shape = [(hy - 9.5, top), (hy - 9.15, top), (y_end, hy - 1.75 - y_end), (y_end, zt), (hy - 9.5, zt)]
    hook = poly_yz(shape, -14.0, 1.9)
    teeth = poly_xz([(-1.5, f + 0.6), (-1.5, f + 0.3 - tooth), (-1.3, zt - tooth), (1.3, zt - tooth), (1.5, f + 0.3 - tooth),
                     (1.5, f + 0.6)], hy - 12, hy - 8.5)
    s = s.fuse(both([hook, teeth], "y"))
    # springy strip beside the tooth, with a floor under its root to keep the slat strong
    zu = top - spring
    cuts = [box(1.9, root, zu - top, 5.5, root + 24, zu)] + [box(x - 0.3, root, -1, x + 0.3, root + 24, top + 1) for x in (2.2, 5.2)]
    s = s.cut(both(cuts, "y"))
    slope = 5.0 * zt / (f + 0.6)
    floor = poly_yz([(root - 0.5, 0), (y_in - slope, 0), (y_in, zt), (y_in, zu - 0.8), (root - 0.5, zu - 0.8)], 1.8, 5.3)
    tip = poly_yz([(hy - 8.4, top), (hy - 7.4, top), (y_end, hy - y_end), (y_end, zu), (hy - 8.4, zu)], 2.5, 4.9)
    s = s.fuse(both([floor, tip], "y")).cut(both([poly_yz(room, 2.5, 5.5)], "y")).fuse(both([poly_yz(shape, 5.5, w)], "y"))
    slots = stops.slots(stops.CLOSEST, stop_most(cy))
    for q in slots:
        q.translate(V(0, 0, top))
    return s.cut(both(slots, "y")).removeSplitter()


def stop_most(cy):
    """Furthest place of a stop from the middle of the slat."""
    return math.floor((cy * CELL / 2 - stops.TRAVEL) / stops.STEP + EPS) * stops.STEP


def make_post(u, nose, pin):
    """Click post for a level of u height units. Origin at its shoulder, standing up; its lip is on the +y side."""
    ln = u * UNIT - BOSS_H
    q, back = PLUG / 2, -PLUG / 2 - 0.2
    fork = poly_yz([(back, 0), (back, -8.6), (back + 1, -9.6), (q - 0.7, -9.6), (q + nose, -6.9), (q + nose, -5.4), (q, -5.6),
                    (q, 1), (back, 1)], -q, q + 0.2)
    mid, small = -q + pin / 2, pin - 2.8       # the pin is flush with the side that lies on the print bed
    s = fuse([box(-q, -POST_Y / 2, 0, q, POST_Y / 2, ln), fork, rprism(pin, pin, 0, ln - 1, ln + 2, mid, 0),
              loft(rwire(pin, pin, 0, ln + 2, mid, 0), rwire(small, small, 0, ln + 5.5, -q + small / 2, 0))])
    rail = 2.65                                # each upright is six printed lines wide
    bay = (ln - 18.6) / 2.0
    r = min(2.5, bay / 2 - 0.1)                # a 6U post has short windows, so their corners shrink too
    x0, x1 = -q - 1, q + 1
    slit = poly_yz([(0.05, -12), (1.8, -12), (1.8, 1.8), (4.8, 4), (4.8, 7.6), (3.9, 7.6), (3.9, 4.5), (0.05, 1.6)], x0, x1)
    return s.cut([yz_plate(POST_Y - 2 * rail, bay, r, x0, x1, 0, at) for at in (11 + bay / 2, ln - 5 - bay / 2)] + [slit]).removeSplitter()


def make_handle(cy, nose, squeeze):
    """Loose handle for a short side. Its outside at x = 7 lies on the print bed; the toes reach in to x = -7."""
    yo = cy * CELL / 2 - 21.25
    z0, thick, bar, leg, reach = FOOT_H + 0.4, 7.0, 7.0, 9.0, 14.0
    outer = yz_plate(2 * yo, HANDLE_H - z0, [0, 0, 13, 13], 0, thick, 0, (HANDLE_H + z0) / 2)
    hook = [(yo + 4.3, z0), (yo + 4.3, z0 + 1.55), (yo + 1.3, z0 + 4.55), (yo - 1, z0 + 10.2)]
    toe = poly_yz([(yo - 1, z0)] + hook, 0, thick)
    zb, zt = z0 + 2.4, HANDLE_H - bar
    inner = yz_plate(2 * yo - 2 * leg, zt - zb, [2, 2, 7, 7], -1, thick + 1, 0, (zt + zb) / 2)
    s = fuse([outer] + both([toe], "y")).cut(inner)
    # deep toes, so it can't rock, with a slope down to them
    x0 = thick - reach
    deep = poly_yz([(yo - 7, z0)] + hook + [(yo - 1, z0 + 18), (yo - 7, z0 + 18)], x0, 0.5)
    slope = poly_xz([(x0 - 1, z0 + 4.8), (0, z0 + 17), (0, z0 + 30), (x0 - 1, z0 + 30)], -yo - 10, yo + 10)
    s = s.fuse(both([deep], "y")).cut(slope).removeSplitter()

    def on(e, axis, at):
        b = e.BoundBox
        lo, hi = (b.XMin, b.XMax) if axis == "x" else (b.ZMin, b.ZMax)
        return abs(lo - at) < 1e-4 and abs(hi - at) < 1e-4

    z_cut = z0 + 4.8 + 12.2 / (reach - thick + 1)             # where the slope meets the tips; that edge stays
    s = s.makeChamfer(0.6, [e for e in s.Edges if on(e, "x", x0) and not on(e, "z", z_cut)])
    # softer edges where the fingers go
    s = s.makeChamfer(1.2, [e for e in s.Edges if on(e, "z", zt) and e.BoundBox.YLength > 5 and e.BoundBox.XLength < 1e-4])
    # narrow ribs under both ends of each toe squeeze it up against the slopes
    z, a, b = FOOT_H - squeeze + 0.1, x0, thick
    rib = [(a + 0.4, z0), (a + 1.8, z), (a + 4.6, z), (a + 4.6, z0 + 0.3), (b - 4.6, z0 + 0.3), (b - 4.6, z0), (b - 3.2, z),
           (b - 0.4, z), (b - 0.4, z0 + 0.4), (a + 0.4, z0 + 0.4)]
    ribs = [poly_xz(rib, yo + 2, yo + 3.2), poly_xz(rib, yo - 5.6, yo - 4.4)]
    lug = poly_xz([(1.2, z0 + 0.4), (1.2, z0), (1.2 + nose, z0 - nose), (3.9, z0 - nose), (3.9, z0 + 0.4)], -7.5, 7.5)
    return s.fuse(both(ribs, "y") + [lug]).removeSplitter()


def grid_legs(cx):
    """Where the grid plate's legs go: in the slots nearest to the walls between its cells."""
    n, last = cx - 1, int(math.floor((cx * CELL / 2 - 30.9) / SLAT_STEP + EPS)) * SLAT_STEP
    walls = [(i - n / 2.0) * CELL for i in range(1, n)]
    xs = sorted({math.copysign(math.floor(abs(x) / SLAT_STEP + 0.5) * SLAT_STEP, x) for x in walls if abs(x) <= last + 2.5})
    return xs if len(xs) > 1 else [-25.0, 25.0]


def make_grid(cx, cy, tooth):
    """Grid plate for a level, in the axes of its frame. NEW: calculated by hand, never printed.
    It rests on the beams' feet like a slat, with the same teeth and the same hooks under the ledges."""
    nx, ny = cx - 1, cy - 1
    hy, w, d = cy * CELL / 2, nx * CELL, ny * CELL
    z0, z1, f = GRID_Z, GRID_Z + GRID_H, FOOT_H
    adds = [rprism(w, d, 4, z0, z1)]
    # ribs under the plate, between the springy lips of the side beams
    xr = min(w / 2, cx * CELL / 2 - 28)
    for j in range(ny + 1):
        y = (j - ny / 2.0) * CELL
        y = max(1.5 - d / 2, min(d / 2 - 1.5, y))
        adds.append(box(-xr, y - 1.5, 4.5, xr, y + 1.5, z0 + 0.2))
    # legs: the hook's 45 degree slope prints without support when the plate lies upside down
    y_end, zt, ys = hy - 5.35, f + 0.1, hy - 9.15
    leg = [(d / 2 - 3, zt), (y_end, zt), (y_end, hy - 1.75 - y_end), (ys, SLAT_H), (ys, z1), (d / 2 - 1.5, z1), (d / 2 - 1.5, z0),
           (d / 2 - 3, z0)]
    tip = [(-1.5, f + 0.6), (-1.5, f + 0.3 - tooth), (-1.3, zt - tooth), (1.3, zt - tooth), (1.5, f + 0.3 - tooth), (1.5, f + 0.6)]
    for x in grid_legs(cx):
        near = min(((i - nx / 2.0) * CELL for i in range(nx + 1)), key=lambda q: abs(q - x))
        if abs(near - x) < 3:
            adds.append(box(near - 1.5, 1 - d / 2, 4.5, near + 1.5, d / 2 - 1, z0 + 0.2))
        adds += both([poly_yz(leg, x - 3, x + 3), poly_xz([(x + a, b) for a, b in tip], hy - 12, hy - 8.5)], "y")
    s = fuse(adds)
    cuts = []
    for i in range(nx):
        for j in range(ny):
            x, y = (i + 0.5 - nx / 2.0) * CELL, (j + 0.5 - ny / 2.0) * CELL
            cuts += [loft(rwire(37.7, 37.7, 1.85, z1 - 1.75, x, y), rwire(41.2, 41.2, 3.6, z1 + 0.01, x, y)),
                     rprism(37.7, 37.7, 1.85, z1 - 3.55, z1 - 1.75, x, y),
                     loft(rwire(36.3, 36.3, 1.15, z1 - 4.25, x, y), rwire(37.7, 37.7, 1.85, z1 - 3.55, x, y)),
                     rprism(36.3, 36.3, 1.15, z0 - 0.01, z1 - 4.25, x, y)]
    return s.cut(cuts).removeSplitter()


def make_top_grid(cx, cy, hole):
    """Grid over the full top of a rack, on four ordinary posts. z = 0 is the shoulder of the posts; the ribs hang below it.
    It keeps the cells of 42 mm right up to its edge, so racks side by side form one grid. NEW: never printed."""
    hx, hy = cx * CELL / 2, cy * CELL / 2
    ex, ey, wall, web = hx - 0.25, hy - 0.25, 1.32, 0.92
    low, floor, top = -7.0, 9.0, 12.75
    g0, g1, flare = floor + 1.3, floor + 2.5, 1.71            # a pocket is narrowest between these heights
    outer = rprism(2 * ex, 2 * ey, 3.75, low, top)
    cells = [((i + 0.5) * CELL - hx, (j + 0.5) * CELL - hy) for i in range(cx) for j in range(cy)]
    lines_x, lines_y = [i * CELL - hx for i in range(cx + 1)], [j * CELL - hy for j in range(cy + 1)]
    # guides for the bins: rails along X with short arms along Y, tapered below
    z = g0 - flare
    guides = [box(-hx, y - 2.15, z, hx, y + 2.15, top) for y in lines_y]
    guides += [box(x - 2.15, y - 8.5, z, x + 2.15, y + 8.5, top) for x in lines_x for y in lines_y]
    wide = 37.7 + 2 * flare
    s = fuse(guides).cut([loft(rwire(wide, wide, 1.85 + flare, z, x, y), rwire(37.7, 37.7, 1.85, g0, x, y)) for x, y in cells])
    # upright ribs from the print bed to the top; the outer ones carry the span from post to post
    ribs = [box(-hx, y - web / 2, low, hx, y + web / 2, top) for y in lines_y]
    ribs += [box(x - web / 2, -hy, low, x + web / 2, hy, top) for x in lines_x]
    ribs.append(outer.cut(rprism(2 * (ex - wall), 2 * (ey - wall), 3.75 - wall, low - 1, top + 1)))
    s = s.fuse(ribs).common(outer)

    # windows that leave a truss: slopes of 45 degrees and bridges of 14 mm print without support
    def rounded(prism, axis):
        return prism.makeFillet(1.5, [e for e in prism.Edges if abs(e.tangentAt(e.FirstParameter).dot(axis)) > 0.999])

    def windows(c, chord, slant):
        wl, peak, end = low + chord, 8.6, 19.0
        yield [(c - peak + wl, wl), (c + peak - wl, wl), (c, peak)]
        for m in (-1, 1):
            yield [(c + m * end, peak + slant - end), (c - m * (8 - peak - slant), 8), (c + m * end, 8)]

    cuts = [rounded(poly_xz(w, -hy - 1, hy + 1), V(0, 1, 0)) for i in range(cx) for w in windows((i + 0.5) * CELL - hx, 3.8, 7.8)]
    cuts += [rounded(poly_yz(w, -hx - 1, hx + 1), V(1, 0, 0)) for j in range(cy) for w in windows((j + 0.5) * CELL - hy, 1.6, 3.6)]
    s = s.cut(cuts)
    # a stiff box around the top of each post, with a pad that rests on its shoulder
    px, py = hx - 9, hy - 9
    bx, by = px - 5.5 - 1.32, py - 8 - 1.32

    def corner(z0, z1, inset=0.0):
        return box(bx + inset, by + inset, z0, hx, hy, z1).common(rprism(2 * (ex - inset), 2 * (ey - inset), 3.75 - inset, z0, z1))

    collar = corner(2, g1).cut(rprism(2 * (hx - 2.15), 2 * (hy - 2.15), 1.85, 1, g1 + 1))
    quarter = [corner(low, 7.4).cut(corner(low, 7.4, 1.32)), corner(0, 2), collar]
    s = s.fuse(both(both(quarter, "x"), "y"))
    # room for the posts to find their way, and their holes with a wide mouth
    holes = [box(px - 4.8, py, low, px + 4.8, hy - 1.13, 0), rprism(hole, hole, 0, 0, 2, px, py),
             loft(rwire(hole + 2.4, hole + 2.4, 0, 0, px, py), rwire(hole, hole, 0, 1.2, px, py)),
             # the first layer of the pad only bridges straight from wall to wall, and the next one closes the hole crosswise on
             # top of it. In a single layer the edge around the hole would print in the air
             box(px - 5.5, py - hole / 2 - 1.2, 0, ex - wall, py + hole / 2 + 1.2, 0.2)]
    s = s.cut(both(both(holes, "x"), "y"))
    # the slopes that a bin sinks into
    return s.cut([loft(rwire(37.7, 37.7, 1.85, g1, x, y), rwire(40.2, 40.2, 3.1, top, x, y)) for x, y in cells]).removeSplitter()


MAKERS = {"foot": make_foot, "end": make_end, "middle": make_mid, "beam": make_beam, "slat": make_slat, "grid": make_grid, "top": make_top_grid,
          "post": make_post, "stop": stops.make, "handle": make_handle}
# grams of PETG per cm3 of solid volume, from sliced parts of 6 x 3 cells with 3 walls, 15% infill and layers of 0.2 mm.
# This is also the order of the parts list
GRAMS = {"foot": 0.87, "end": 0.905, "middle": 0.84, "beam": 0.897, "slat": 0.72, "grid": 1.01, "top": 1.115, "post": 1.035,
         "stop": 1.13, "handle": 0.745}
LIGHT, ORANGE = (0.81, 0.78, 0.74), (1.0, 0.42, 0.10)
IS_ORANGE = ("stop", "post", "handle")
QUADS = ((1, 1), (-1, 1), (-1, -1), (1, -1))
_CACHE = {}


def part_shape(key):
    """A fresh copy of a part, in its own axes."""
    if key not in _CACHE:
        _CACHE[key] = one(MAKERS[key[0]](*key[1:]))
    return _CACHE[key].copy()


def part_name(key):
    """Name for the parts list and the print file, in the user's language."""
    k = key[0]
    if k == "post":
        return T("Post %dU", key[1])
    if k == "stop":
        # right and left as seen by someone who stands at a handle and looks into the rack
        return "%s %s" % (T(stops.by_name(key[1]).label) if key[1] else T("Side stop"), T("right") if key[2] > 0 else T("left"))
    if k == "beam":
        return T("Side beam %d cells" if key[4] else "Side beam %d cells, slat in last slot", key[1])
    if k == "grid":
        return T("Grid plate %dx%d NEW", key[1] - 1, key[2] - 1)
    if k == "top":
        return T("Top grid %dx%d", key[1], key[2])
    if k == "end":
        return T("End piece %d deep", key[1])
    if k == "middle":
        return T("Middle piece %d deep NEW", key[1])
    return T({"foot": "Foot", "handle": "Handle %d deep", "slat": "Slat %d deep"}[k], *([key[1]] if k != "foot" else []))


def is_orange(key):
    return key[0] in IS_ORANGE


def colour(key):
    return ORANGE if is_orange(key) else LIGHT


def flat_turns(key):
    """Turns (axis, degrees) that lay a part down as it should be printed: meant to need no supports."""
    k = key[0]
    if k in ("slat", "grid"):
        return [((1, 0, 0), 180)]                               # upside down
    if k == "stop":
        return [((1, 0, 0), -90 if key[2] > 0 else 90)]         # on its end edge
    if k == "post":
        return [((0, 1, 0), -90)]                               # on its side, x -> z
    if k == "handle":
        return [((0, 1, 0), 90)]                                # on its outside, x -> -z
    return []


# ------------------------------------------------------------------ keys
def foot_key(S):
    return ("foot", S["pin"])


def end_key(S):
    return ("end", S["cells_y"], S["socket"], S["beam_play"])


def middle_key(S):
    return ("middle", S["cells_y"], S["socket"], S["beam_play"])


def beam_key(S, cx=None, rest=True):
    return ("beam", cx or bays(S["cells_x"])[0], S["beam_nose"], S["beam_rib"], rest)


def slat_key(S):
    return ("slat", S["cells_y"], S["slat_tooth"], S["slat_spring"])


def grid_key(S, cx=None):
    return ("grid", cx or bays(S["cells_x"])[0], S["cells_y"], S["slat_tooth"])


def top_key(S):
    return ("top", S["cells_x"], S["cells_y"], S["socket"])


def post_key(S, u):
    return ("post", u, S["post_nose"], S["pin"])


def handle_key(S):
    return ("handle", S["cells_y"], S["handle_nose"], S["handle_rib"])


# ------------------------------------------------------------------ rules
def level_height(u):
    return u * UNIT


def bays(cx):
    """(cells per side beam, distance from the middle of the rack to the middle of each beam, 0 with one beam)."""
    return (cx, 0.0) if cx <= MAX_BAY else (cx // 2, cx // 2 * CELL / 2)


def middles(cx):
    """Middles of the bays along X."""
    _, off = bays(cx)
    return [off, -off] if off else [0.0]


def max_grid(cx, cy):
    """Largest grid that fits inside each bay: the end pieces and side beams take half a cell on every side."""
    return bays(cx)[0] - 1, cy - 1


def grid_text(cx, cy):
    return T("%d x %d cells" if cx <= MAX_BAY else "2 times %d x %d cells", *max_grid(cx, cy))


def _slat_max(cx):
    return math.floor((bays(cx)[0] * CELL / 2 - 30.9) / SLAT_STEP + EPS) * SLAT_STEP


def largest(S, u=None, half=False, top=False):
    """Largest object that fits in a level: width, depth and, for a level of u units, height. top: under the grid on top.
    With a middle piece that is one object across the middle, or with half=True one in half the rack."""
    c, off = S["clearance"], bays(S["cells_x"])[1]
    # front to back a big object may sit closer than its usual clearance, but not touch
    w, d = 2 * (_slat_max(S["cells_x"]) + stops.REACH - c), 2 * (S["cells_y"] * CELL / 2 - 5.15 - min(c, 0.25))
    if off and not half:
        w, d = w + 2 * off, S["cells_y"] * CELL - MID_SLIT
    h = 0 if u is None else level_height(u - TOP_U * top) - OBJ_Z - LIFT
    return tuple(math.floor(v * 10 + EPS) / 10 for v in (w, d, h))


def fits(w, d, S):
    return any(w <= a + EPS and d <= b + EPS for a, b, _ in (largest(S), largest(S, half=True)))


def units_for(h, top=False):
    """Height units that a level needs for an object of height h. May be more than MAX_U. top: under the grid on top."""
    return max(MIN_U, int(math.ceil((OBJ_Z + h + LIFT) / UNIT - EPS))) + TOP_U * top


def widths():
    """Numbers of cells that a rack can be wide: with a middle piece only even ones."""
    return [n for n in range(CELLS_X[0], CELLS_X[1] + 1) if n <= MAX_BAY or n % 2 == 0]


def depths():
    return list(range(CELLS_Y[0], CELLS_Y[1] + 1))


def heights():
    return list(range(MIN_U, MAX_U + 1))


def cells_for(w, d, S, corners=False):
    """Smallest rack for an object, at will only with corner stops, or None if there isn't any."""
    ok = [(cx * cy, cy, cx) for cy in depths() for cx in widths()
          if fits(w, d, dict(S, cells_x=cx, cells_y=cy)) and (not corners or place_stops(w, d, dict(S, cells_x=cx, cells_y=cy))[2])]
    return (min(ok)[2], min(ok)[1]) if ok else None


def correct(name, value):
    """(allowed value, friendly explanation if it was changed) for a number that someone typed.
    name: "width" or "depth" of the rack in cells, "beam" for the cells of one side beam, or "height" in units."""
    if name == "width":
        v = min((n for n in widths() if n >= value), default=CELLS_X[1])
        why = ("A rack is at least 3 cells wide, otherwise there is no room between the corners." if value < CELLS_X[0]
               else "A rack goes up to 12 cells wide. Feel free to put a second one beside it." if value > CELLS_X[1]
               else "Above 6 cells it goes by twos, because a support comes exactly in the middle.")
    elif name == "beam":
        v = max(CELLS_X[0], min(MAX_BAY, value))
        why = "One side beam is 3 to 6 cells long. A wider rack uses two in a row."
    elif name == "depth":
        v = max(CELLS_Y[0], min(CELLS_Y[1], value))
        why = ("A rack is at least 3 cells deep, otherwise there is no room for the handle." if value < v
               else "A rack goes up to 5 cells deep. Need more? Put a second rack behind it.")
    else:
        v = max(MIN_U, min(MAX_U, value))
        why = ("A level is at least 6U high, otherwise the handle is in the way." if value < v
               else "A level goes up to 21U high. Longer posts don't exist yet.")
    return v, "" if v == value else T(why)


def place_stops(w, d, S):
    """(middle of the object along X, place of the slats, name of the corner stop or "" for side stops, place of the stops)."""
    cx, cy, c = S["cells_x"], S["cells_y"], S["clearance"]
    n, off = bays(cx)
    hy = cy * CELL / 2
    # an object lies across the middle piece if it is slim enough to pass between its blocks and long enough
    across = bool(off) and d <= cy * CELL - MID_SLIT + EPS and w >= MID_LONG - EPS
    x = 0.0 if across else off
    base = off - x                                              # slots count from the middle of each beam

    def slat_at(reach):
        s = base + min(_slat_max(cx), math.ceil((w / 2 + c - reach - base) / SLAT_STEP - EPS) * SLAT_STEP)
        return s if base else max(15.0, s)                      # closer than 15 the two slats would touch

    most = stop_most(cy)
    # a corner stop if one fits beside the end pieces, otherwise the side beams hold the object front and back
    for k in stops.CORNERS:
        slat, at = slat_at(k.reach), max(k.least, math.ceil((d / 2 + c - k.inner) / stops.STEP - EPS) * stops.STEP)
        if d / 2 + c <= hy - k.room + EPS and at <= most and slat + k.reach + stops.WALL <= n * CELL / 2 + base - k.side + EPS:
            return x, slat, k.name, at
    return x, slat_at(stops.REACH), "", 21.0


def _limit(size, ok):
    """Largest whole mm not above size for which ok(size) holds, or None."""
    return next((v for v in range(int(math.floor(size + EPS)), 0, -1) if ok(v)), None)


def why_no_corners(w, d, S):
    """One plain line about why an object that fits gets side stops, or "" if it has corner stops."""
    if place_stops(w, d, S)[2] or not fits(w, d, S):
        return ""
    deep, wide = _limit(d, lambda v: place_stops(w, v, S)[2]), _limit(w, lambda v: place_stops(v, d, S)[2])
    if deep and (not wide or d - deep <= w - wide):
        text = T("corner stops go up to %d mm deep here, and your object is %s mm", deep, number(d))
    elif wide:
        text = T("corner stops go up to %d mm wide here, and your object is %s mm", wide, number(w))
    else:
        text = T("your object is too large for corner stops in this rack")
    more = cells_for(w, d, dict(S), corners=True)
    if more:
        more = T(" A rack of %d x %d cells does get them.", *more)
    return T("4 side stops, no corner stops: %s. The side beams hold it front and back.", text) + (more or "")


def number(v):
    return ("%g" % round(v, 1)).replace(".", "," if language() == "nl" else ".")


def fit_object(w, d, S):
    """Where slats and stops go for an object of w x d, with warnings. x = middle of the object."""
    x, slat, corner, at = place_stops(w, d, S)
    off, warn = bays(S["cells_x"])[1], []
    if not fits(w, d, S):
        a, b = largest(S)[:2], largest(S, half=True)[:2]
        text = T("%g x %g mm doesn't fit: there is room for %g x %g mm", w, d, *b)
        warn.append(text + (T(" or, across the middle, %g x %g mm", *a) if off else ""))
    if w < 60 or d < 50:
        warn.append(T("Smaller than 60 x 50 mm: the stops can't get close enough together to hold it"))
    return dict(x=x, slat=slat, stop=at, corner=corner, warn=warn)


def base_parts(S):
    """Feet: (key, degrees about Z, position), from the middle of the rack at the underside of the feet."""
    hx, hy = S["cells_x"] * CELL / 2, S["cells_y"] * CELL / 2
    out = [(foot_key(S), 90 * i, (sx * (hx - 21), sy * (hy - 21), 0)) for i, (sx, sy) in enumerate(QUADS)]
    if S["cells_x"] > MAX_BAY:
        out += [(foot_key(S), 0, (-21, hy - 21, 0)), (foot_key(S), 270, (-21, 21 - hy, 0))]
    return out


def level_parts(fit, S, u, have):
    """Everything of one level, from the middle of the underside of its frame. have = names of the pieces in it."""
    hx, hy = S["cells_x"] * CELL / 2, S["cells_y"] * CELL / 2
    mid, x = middles(S["cells_x"]), fit["x"]
    wide = len(mid) > 1
    out = []
    # a slat in the last slot needs the room of the rests behind the beams' lips, and so does a large stop one slot before it
    room = SLAT_STEP if "Stops" in have and fit["corner"] == "large" else 0
    rest = "Slats" not in have or x + fit["slat"] - mid[0] < _slat_max(S["cells_x"]) - room - EPS
    if wide and "EndPieces" in have:
        out.append((middle_key(S), 0, (0, 0, 0)))
    for sx in (1, -1):
        turn = 0 if sx > 0 else 180
        if "EndPieces" in have:
            out.append((end_key(S), turn, (sx * hx, 0, 0)))
        if "SideBeams" in have:
            out += [(beam_key(S, rest=rest), turn, (m, sx * hy, 0)) for m in mid]
        if "Slats" in have:
            out.append((slat_key(S), turn, (x + sx * fit["slat"], 0, 0)))
        if "Stops" in have:
            out += [(stops.key(fit["corner"], sx * sy, S), turn, (x + sx * fit["slat"], sy * fit["stop"], SLAT_H))
                    for sy in (1, -1)]
        if "Handles" in have:
            out.append((handle_key(S), turn, (sx * (hx - 7.5), 0, 0)))
    if "GridPlate" in have:
        out += [(grid_key(S), 0, (m, 0, 0)) for m in mid]
    if "TopGrid" in have:
        out.append((top_key(S), 0, (0, 0, level_height(u))))
    if "Posts" in have:                                         # the lip points to the nearest long side
        out += [(post_key(S, u), 0 if sy > 0 else 180, (sx * (hx - 9), sy * (hy - 9), BOSS_H)) for sx, sy in QUADS]
        if wide:
            out += [(post_key(S, u), 0 if sy > 0 else 180, (-9, sy * (hy - 9), BOSS_H)) for sy in (1, -1)]
    return out


def lift_text(cx):
    return T("Lift these long levels one at a time, with at most %s kg in the middle or %s kg spread out", *map(number, LIFT_KG[cx]))


def test_parts(S, grid=False, mid=False):
    """A small frame of 3 cells wide with one of everything that clicks or slides."""
    keys = [end_key(S)] * 2 + [beam_key(S, 3)] * 2 + [foot_key(S), slat_key(S), post_key(S, TEST_U), handle_key(S),
                                                      stops.key("", 1, S)]
    keys += [stops.key(k.name, 1, S) for k in stops.CORNERS]
    return keys + ([grid_key(S, 3)] if grid else []) + ([middle_key(S)] if mid else [])


# ------------------------------------------------------------------ loose parts
# kind: (what it is measured by, the fits that matter for it, how many go in one level (more in a wide rack))
LOOSE = {
    "Post": ("height", ("PostNose", "PinSize"), (4, 6)),
    "Foot": ("", ("PinSize",), (4, 6)),
    "End piece": ("depth", ("SocketHole", "BeamPlay"), (2, 2)),
    "Side beam": ("beam", ("BeamNose", "BeamRib"), (2, 4)),
    "Slat": ("depth", ("SlatTooth", "SlatSpring"), (2, 2)),
    "Corner stop": ("side", ("StopPlay",), (4, 4)),
    "Large corner stop": ("side", ("StopPlay",), (4, 4)),
    "Side stop": ("side", ("StopPlay",), (4, 4)),
    "Handle": ("depth", ("HandleNose", "HandleRib"), (2, 2)),
    "Grid plate": ("beam depth", ("SlatTooth",), (1, 2)),
    "Middle piece": ("depth", ("SocketHole", "BeamPlay"), (0, 1)),
    "Top grid": ("beam depth full", ("SocketHole",), (1, 1)),
}
SIDES = ["Left and right", "Left", "Right"]


def loose_keys(kind, S, u, n, side):
    """n times one part. S["cells_x"] counts the cells of one side beam here."""
    if "side" in LOOSE[kind][0]:
        order = {"Left": (-1, -1), "Right": (1, 1)}.get(side, (1, -1))
        corner = next((k.name for k in stops.CORNERS if k.label == kind), "")
        return [stops.key(corner, order[k % 2], S) for k in range(n)]
    return [{"Foot": foot_key, "End piece": end_key, "Middle piece": middle_key, "Side beam": beam_key, "Slat": slat_key,
             "Handle": handle_key, "Grid plate": grid_key, "Top grid": top_key, "Post": lambda S: post_key(S, u)}[kind](S)] * n


def compound(parts):
    """(compound, face counts and colours) of placed parts, in the order given."""
    shapes, faces = [], []
    for key, rot, pos in parts:
        s = part_shape(key)
        if rot:
            s.rotate(V(0, 0, 0), V(0, 0, 1), rot)
        s.translate(V(*pos))
        shapes.append(s)
        faces += [len(s.Faces), 1 if is_orange(key) else 0]
    return (Part.makeCompound(shapes) if shapes else Part.Shape()), faces
