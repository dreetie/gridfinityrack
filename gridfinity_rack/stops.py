# -*- coding: utf-8 -*-
"""The stops that slide along a slat and hold an object.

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
STEP = 3.0               # notches on the slat
OUT = REACH + WALL       # outside of the upright edge
END = 7.4                # outside of the second edge

# name: (height of the ridge or tooth, thickness of the springy lip or 0 for none)
TYPES = {"Light": (0.5, 1.15), "Medium": (0.6, 1.3), "Firm": (0.7, 1.45), "No spring": (0.6, 0.0)}
DEFAULT = "Medium"
# same layout as shapes.FITS
FITS = [("StopPlay", "stop_play", "Sideways play of the stop", 0.2, 0.1, 0.35, 0.05, "Larger = looser")]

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
    return ("stop", corner, side, S["stop_type"], S["stop_play"])


def make(corner, side, kind, play):
    """z = 0 is the top of the slat."""
    click, spring = TYPES[kind]
    draw = by_name(corner).make if corner else _side
    s = draw(play, click, spring).removeSplitter()
    return s if side > 0 else mirrored(s, "y")


def by_name(name):
    return next(c for c in CORNERS if c.name == name)


def _side(play, click, spring):
    return (_springy if spring else _rigid)(False, play, click, spring)


def _standard_corner(play, click, spring):
    return (_springy if spring else _rigid)(True, play, click, spring)


def _ridge(click, x0, x1):
    w = 0.1 + 0.72 * (click + 0.2)
    return poly_yz([(-6 - w, 0.2), (-6.1, -click), (-5.9, -click), (-6 + w, 0.2)], x0, x1)


def _end_edge(corner, xo):
    """Second edge of a corner stop; the side stop just gets a 0.3 mm thicker foot to print on."""
    return box(-xo if corner else REACH, CORNER_IN, 0, OUT if corner else OUT + 0.3, END, PAD + EDGE_H)


def _springy(corner, play, click, t):
    """A lip across the stop bends along the printed layers and carries the ridge. Drawn for side = +1."""
    xi = SLAT_W / 2 + play
    xo, root, a, top = xi + 1.6, xi + 2.3, -10.6, PAD + EDGE_H
    low = -FLANGE - 0.2 - 1.5                 # 0.2 mm of room up and down

    def slant(x, y0):                         # prints without support
        return y0 - (root - x) / 1.54

    tab, r = -xo - 2.9, root + 0.5
    return fuse([
        poly_xy([(-xo, END), (OUT, END), (OUT, a), (root, a), (root, slant(root, 4.9)), (-xo, slant(-xo, 4.9))], 0, PAD),
        box(REACH, a, 0, OUT, END, top), _end_edge(corner, xo),
        # hooks in the slat's side grooves; the outer one stays clear of the lip
        box(-xi - 1.6, -4.5, low, -xi, END, 0.1), box(xi, a, low, xi + 4.3, END, -0.45),
        box(root, a, -0.5, root + 2, END, 0.1), box(xi, CORNER_IN, -0.5, xi + 4.3, END, 0.1),
        box(-xi - 0.1, -4.5, low, 1 - xi, END, low + 1.5), box(xi - 1, -8.0, low, xi + 0.1, END, low + 1.5),
        # the lip, a button that keeps it shut under an object, its end to grab, and the ridge
        poly_xy([(r, slant(r, 4)), (r, a), (tab, a), (tab, slant(tab, 4))], 0.1, 0.1 + t),
        box(-3.5, -7.6, 0.2, 0.5, -5.2, PAD - 0.15),
        poly_xy([(tab, slant(tab, 4)), (tab, a), (tab + 1.2, a), (tab + 1.2, slant(tab + 1.2, 4))], -1.2, 0.2),
        _ridge(click, -3.4, -0.4)])


def _rigid(corner, play, tooth, _):
    """Nothing bends: the play in the grooves is larger than the tooth, so a lifted stop slides freely."""
    xi, a, top = SLAT_W / 2 + play, -8.0, PAD + EDGE_H
    xo, low = xi + 1.6, -FLANGE - tooth - 0.15 - 1.05
    hooks = both([box(xi, a, low, xo, END, 0.1), box(xi - 1, a, low, xi + 0.1, END, low + 1.05)], "x")
    return fuse([box(-xo, a, 0, OUT, END, PAD), box(REACH, a, 0, OUT, END, top), _end_edge(corner, xo)] + hooks
                + [_ridge(tooth, -3.4, 3.4)])


def _large_corner(play, click, spring):
    """Corner stop for objects that nearly fill the rack. It has the lip and hooks of the standard one, but its walls
    stand further out: beside the blocks of the end piece and over the ledge of the side beam. Always with a spring."""
    # Its hooks are longer, so it needs more play, a lower ridge and a thinner lip than the standard one to slide as
    # easily. The ridge and lip of the best of three test prints in PLA, with a little less play.
    play, click = play + 0.05, click - 0.1
    t = (spring or TYPES[DEFAULT][1]) - 0.15
    xi = SLAT_W / 2 + play
    xo, root, a, tail, front, top = xi + 1.6, xi + 2.3, -10.6, -17.7, 12.6, PAD + EDGE_H
    lip, low, tall = -FLANGE - 0.3, -FLANGE - 1.7, top + 2
    e0, e1, x0, x1 = LARGE_REACH, LARGE_REACH + WALL, -14.0, 11.4

    def slant(x, y0):                         # prints without support
        return y0 - (root - x) / 1.54

    tab, r = -xo - 2.9, root + 0.5
    body = fuse([
        poly_xy([(-xo, 10.5), (x1, 10.5), (x1, a), (root, a), (root, slant(root, 4.9)), (-xo, slant(-xo, 4.9))], 0, PAD),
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
        poly_yz([(8.2, 0.1), (5.6, low), (-4.5, low), (-4.5, 0.1)], -xo, -xi),
        poly_yz([(10.4, -0.45), (7.9, low), (tail, low), (tail, -0.45)], xi, 10),
        box(root, tail, -0.5, root + 2, 10.4, 0.1), box(xi, 8, -0.5, 10, 10.4, 0.1),
        poly_yz([(6.5, lip), (5.6, low), (-4.5, low), (-4.5, lip)], -xi - 0.1, 1 - xi),
        box(xi - 1, -8, low, xi + 0.1, 7.8, lip),
        # the lip with its button, the end to grab, and the ridge
        poly_xy([(r, slant(r, 4)), (r, a), (tab, a), (tab, slant(tab, 4))], 0.1, 0.1 + t),
        box(-3.5, -7.6, 0.2, 0.5, -5.2, PAD - 0.15),
        poly_xy([(tab, slant(tab, 4)), (tab, a), (tab + 1.2, a), (tab + 1.2, slant(tab + 1.2, 4))], -1.2, 0.2),
        _ridge(click, -3.4, -0.4)])
    # what hangs over while printing on the second edge starts at 45 degrees, so it needs no support
    return body.cut(Part.makeCompound([
        poly_yz([(10.5, 1), (14, 1), (14, -5), (4.5, -5)], -25, 25),
        poly_yz([(-11.7, 0.9), (-11.7, -0.1), (-12.7, -0.1)], 13.9, 22),
        poly_xy([(-xi, 5.6), (-xi, 9), (1.1 - xi, 9), (1.1 - xi, 4.5)], -5.55, -0.55),
        poly_xy([(xi, 5.3), (xi, 9), (xi - 1.1, 9), (xi - 1.1, 4.2)], -5.55, -0.55)]))


LARGE_REACH, LARGE_IN = 18.5, 9.6
CORNERS = [Corner("standard", "Corner stop", REACH, CORNER_IN, 13.0, 24.4, 21.0, _standard_corner),
           Corner("large", "Large corner stop", LARGE_REACH, LARGE_IN, 8.4, 15.0, 18.0, _large_corner)]
