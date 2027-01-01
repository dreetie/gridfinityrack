# -*- coding: utf-8 -*-
"""The stops that slide along a slat and hold an object.

Two upright teeth under each stop stand in slots across the slat, so a push from the object can't move it. Nothing bends:
lift a stop LIFT to slide it, and the weight of the object keeps its teeth down.

A side stop has one upright edge. A corner stop has a second one, so it holds a corner of 90 degrees.
CORNERS lists the corner stops that exist, best one first: a level uses the first one that fits its object.
To add a new corner stop, write its make function and put one line in CORNERS; the rules, forms, loose parts and
print files pick it up from there.
"""
from collections import namedtuple
import Part
from .geometry import both, box, fuse, mirrored, poly_xy, poly_yz

SLAT_W = 13.0
FLANGE = 2.4             # thickness of the slat above its side grooves
PAD = 1.6                # the object rests on this pad
EDGE_H = 4.0             # upright edge above the pad
TRAVEL = 17.5            # how far the middle of a stop has to stay from the long side of the rack
REACH = 13.5             # inside of the upright edge, from the middle of the slat
WALL = 2.4
CORNER_IN = 5.0          # inside of the standard corner stop's second edge, from the middle of the stop
STEP = 3.0               # from one slot of the slat to the next
OUT = REACH + WALL       # outside of the upright edge
END = 7.4                # outside of the second edge
TOOTH, TOOTH_W = 1.2, 1.3          # height and thickness of the teeth
SLOT, SLOT_DEEP = 1.65, 1.45       # width and depth of the slots
TEETH = (6.75, -5.25)    # middles of the teeth, from the middle of the stop; a multiple of STEP apart
SLOT_X = -4.0            # the slots end here: they only cut the slat's outer edge, because longer ones weaken it too much
LIFT = TOOTH + 0.25      # room under the slat's flange, so that the teeth can come out
HOOK_Y = 7.95            # the hooks end on the slope y = HOOK_Y + z: clear of the side beam's foot, also in the last place
# same layout as shapes.FITS
FITS = [("StopPlay", "stop_play", "Sideways play of the stop", 0.15, 0.05, 0.35, 0.05, "Larger = looser")]

# label:  what the user reads
# reach:  inside of the first edge, from the middle of the slat
# inner:  inside of the second edge, from the middle of the stop towards the long side of the rack
# room:   how far the object and its clearance have to stay from the long side of the rack
# side:   how far the outside of the first edge has to stay from the short side of the rack
# least:  closest that the stop may come to the middle of the slat
# make:   function(play, click, spring) that draws the stop for side = +1, z = 0 on top of the slat
Corner = namedtuple("Corner", "name label reach inner room side least make")


def key(corner, side, S):
    """corner: name of a corner stop, or "" for a side stop. side: +1 or -1, the mirror version."""
    return ("stop", corner, side, S["stop_play"])


def make(corner, side, play):
    """z = 0 is the top of the slat."""
    s = (by_name(corner).make if corner else _side)(play).removeSplitter()
    return s if side > 0 else mirrored(s, "y")


def slots(first, last):
    """What to cut out of a slat with its top at z = 0, for stops that stand from first to last (middles, y > 0)."""
    n = int(round((last + TEETH[0] - first - TEETH[1]) / STEP))
    ys = [first + TEETH[1] + STEP * k for k in range(n + 1)]
    return [box(-SLAT_W / 2 - 1, y - SLOT / 2, -SLOT_DEEP, SLOT_X, y + SLOT / 2, 1) for y in ys]


def by_name(name):
    return next(c for c in CORNERS if c.name == name)


def _side(play):
    return _standard(False, play)


def _standard_corner(play):
    return _standard(True, play)


def _teeth(xi):
    return [box(-xi, y - TOOTH_W / 2, -TOOTH, SLOT_X - 0.3, y + TOOTH_W / 2, 0.2) for y in TEETH]


def _lip_starts(xi):
    """What to cut off the hooks' lips, so that they start at 45 degrees as printed."""
    low, y = -FLANGE - LIFT - 2, HOOK_Y - FLANGE - LIFT - 2.4
    return [poly_xy([(-xi, y + 1.6), (-xi, 9), (1.1 - xi, 9), (1.1 - xi, y + 0.5)], low, -FLANGE - 0.1),
            poly_xy([(xi, y + 1.6), (xi, 9), (xi - 1.1, 9), (xi - 1.1, y + 0.5)], low, -FLANGE - 0.1)]


def _standard(corner, play):
    """Drawn for side = +1."""
    xi, a = SLAT_W / 2 + play, -8.0
    xo, lip = xi + 1.6, -FLANGE - LIFT
    low = lip - 1.0
    # the hooks end on a slope, to pass the foot of the side beam
    hooks = both([poly_yz([(a, 0.1), (END, 0.1), (END, END - HOOK_Y), (HOOK_Y + low, low), (a, low)], xi, xo),
                  poly_yz([(a, lip), (HOOK_Y + lip, lip), (HOOK_Y + low, low), (a, low)], xi - 1, xi + 0.1)], "x")
    # second edge of a corner stop; the side stop just gets a 0.3 mm thicker foot to print on
    end = box(-xo if corner else REACH, CORNER_IN, 0, OUT if corner else OUT + 0.3, END, PAD + EDGE_H)
    s = fuse([box(-xo, a, 0, OUT, END, PAD), box(REACH, a, 0, OUT, END, PAD + EDGE_H), end] + hooks + _teeth(xi))
    return s.cut(Part.makeCompound(_lip_starts(xi)))


def _large_corner(play):
    """Corner stop for objects that nearly fill the rack. It has the teeth and hooks of the standard one, but its walls
    stand further out: beside the blocks of the end piece and over the ledge of the side beam."""
    xi = SLAT_W / 2 + play + 0.05             # its hooks are longer, so it needs a little more play
    xo, root, a, tail, front, top = xi + 1.6, xi + 2.3, -10.6, -17.7, 12.6, PAD + EDGE_H
    lip, tall = -FLANGE - LIFT, top + 2
    low = lip - 1.0
    e0, e1, x0, x1 = LARGE_REACH, LARGE_REACH + WALL, -14.0, 11.4
    body = fuse([
        poly_xy([(-xo, 10.5), (x1, 10.5), (x1, a), (root, a), (root, -8), (-xo, -8)], 0, PAD),
        # first edge, on an arm that grows at 45 degrees and passes thinly over the block of the end piece
        box(e0, tail, 0, e1, -14, top),
        poly_xy([(root + 0.2, 0.5), (14, -4.3), (14.01, -11.8), (e1 + 0.02, -11.8), (e1 + 0.02, tail), (root + 0.2, tail)], 0, PAD),
        poly_xy([(root + 0.3, 0.4), (e1, -11.2), (e1, -12), (root + 0.3, -12)], 0.8, PAD),
        poly_yz([(-11.4, 1.2), (-14.2, 1.2), (-14.2, top)], e0, e1),
        # second edge, which starts above the ledge of the side beam, with fillings where it joins the pad
        box(x0, LARGE_IN, 0, x1, 10.5, tall), box(x0, LARGE_IN + 0.2, 1, x1, front, tall),
        poly_xy([(-xo + 0.2, 3.4), (-xo + 1.2, 3.4), (-xo + 1.2, 10), (x0, 10), (x0 - 0.01, 9)], 0, PAD),
        poly_yz([(LARGE_IN - 0.55, PAD - 0.1), (LARGE_IN + 0.2, PAD - 0.1), (LARGE_IN + 0.2, PAD + 0.65)], x0, x1),
        # hooks in the slat's side grooves; their ends slope, to print without support above the second edge
        poly_yz([(HOOK_Y + 0.1, 0.1), (HOOK_Y + low, low), (-8, low), (-8, 0.1)], -xo, -xi),
        poly_yz([(HOOK_Y + 0.1, 0.1), (HOOK_Y + low, low), (tail, low), (tail, 0.1)], xi, 10),
        poly_yz([(HOOK_Y + lip, lip), (HOOK_Y + low, low), (-8, low), (-8, lip)], -xi - 0.1, 1 - xi),
        poly_yz([(HOOK_Y + lip, lip), (HOOK_Y + low, low), (-10, low), (-10, lip)], xi - 1, xi + 0.1)] + _teeth(xi))
    # what hangs over while printing on the second edge starts at 45 degrees, so it needs no support
    return body.cut(Part.makeCompound(_lip_starts(xi) + [
        poly_yz([(10.5, 1), (14, 1), (14, -6), (3.5, -6)], -25, 25),
        poly_yz([(-11.7, 0.9), (-11.7, -0.1), (-12.7, -0.1)], 13.9, 22)]))


LARGE_REACH, LARGE_IN = 18.5, 9.6
CLOSEST = 18.0           # no stop comes closer to the middle of the slat than this
CORNERS = [Corner("standard", "Corner stop", REACH, CORNER_IN, 13.0, 24.4, 21.0, _standard_corner),
           Corner("large", "Large corner stop", LARGE_REACH, LARGE_IN, 8.4, 15.0, CLOSEST, _large_corner)]
