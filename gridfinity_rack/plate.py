# -*- coding: utf-8 -*-
"""Reads a baseplate: where its cells are and how high their floor is, wherever the plate stands and however it is
turned. Knows the plates of the Gridfinity Workbench, and measures any other plate with 42 mm cells."""
import FreeCAD as App
from . import shapes

EPS = 1e-3
_SEEN = {}


class Plate:
    """frame: from plate axes (origin in the corner of cell 0,0, z = 0 where a foot stands) to the document."""

    def __init__(self, frame, nx, ny, pitch=shapes.CELL, gaps=()):
        self.frame, self.nx, self.ny, self.pitch, self.gaps = frame, nx, ny, pitch, set(gaps)

    @property
    def usable(self):
        return abs(self.pitch - shapes.CELL) < 0.05 and self.nx > 0 and self.ny > 0


def is_plate(o):
    """A baseplate that can be found without being pointed at."""
    if type(getattr(o, "Proxy", None)).__module__.startswith(__package__) or not hasattr(o, "Shape") or o.Shape.isNull():
        return False
    if hasattr(o, "Baseplate") and hasattr(o, "xGridSize"):
        return bool(o.Baseplate)
    names = (o.Name + " " + o.Label).lower()
    # a Body shows the same shape as the plate inside it
    return "baseplate" in names and bool(o.Shape.Solids) and not any(is_plate(x) for x in getattr(o, "Group", []))


def plates(doc):
    return [o for o in doc.Objects if is_plate(o)]


def _num(v):
    return float(getattr(v, "Value", v))


def _world(o):
    """Placement of the object's own axes in the document, also inside a Part or Body."""
    try:
        return o.getGlobalPlacement()
    except Exception:
        return o.Placement


def _local(o):
    s = o.Shape.copy()
    s.Placement = o.Placement.inverse().multiply(s.Placement)
    return s


def _foot_height(shape, x, y, lo, hi):
    """Lowest height at which a foot in the cell with middle x, y is free of the plate."""
    foot = shapes.part_shape(("foot", 7.6))
    cell = shape.common(shapes.box(x - 21, y - 21, lo - 1, x + 21, y + 21, hi + 1))

    def hits(z):
        f = foot.copy()
        f.translate(App.Vector(x, y, z))
        return f.common(cell).Volume > 1.0

    if not hits(lo):
        return lo
    a, b = lo, hi
    for _ in range(9):
        m = (a + b) / 2
        a, b = (m, b) if hits(m) else (a, m)
    return round(b, 2)


def _measure(o):
    """(x, y, z, nx, ny, missing cells) of an unknown plate, in its own axes: looks for square pockets 42 mm apart."""
    s = _local(o)
    bb = s.optimalBoundingBox(False)
    key = (o.Document.Name, o.Name, round(s.Volume, 2), tuple(round(v, 3) for v in (bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax)))
    if key not in _SEEN:
        mids = []
        for w in s.slice(App.Vector(0, 0, 1), bb.ZMax - 2.5):
            c = w.BoundBox
            if 35 < c.XLength < 42.1 and 35 < c.YLength < 42.1:
                mids.append(((c.XMin + c.XMax) / 2, (c.YMin + c.YMax) / 2))
        best = None
        if mids:
            x0, y0 = min(x for x, _ in mids), min(y for _, y in mids)
            cells = {(int(round((x - x0) / shapes.CELL)), int(round((y - y0) / shapes.CELL))) for x, y in mids}
            if all(abs((v - v0 + 21) % shapes.CELL - 21) < 0.3 for x, y in mids for v, v0 in ((x, x0), (y, y0))):
                nx, ny = max(i for i, _ in cells) + 1, max(j for _, j in cells) + 1
                x, y = mids[0]
                z = _foot_height(s, x, y, max(bb.ZMin, bb.ZMax - 6.0), bb.ZMax + 0.1)
                holes = {(i, j) for i in range(nx) for j in range(ny)} - cells
                best = (x0 - shapes.CELL / 2, y0 - shapes.CELL / 2, z, nx, ny, holes)
        _SEEN[key] = best
    return _SEEN[key]


def read(o):
    """The plate as a Plate, or None if this isn't one."""
    if o is None or not hasattr(o, "Shape") or o.Shape.isNull():
        return None
    if hasattr(o, "Baseplate") and hasattr(o, "xGridSize"):
        # Gridfinity Workbench: the floor of the pockets lies one profile height under the top. Under it a plate with
        # magnets or screws goes on, so the underside of the plate says nothing
        px, py = _num(o.xGridSize), _num(o.yGridSize)
        z = _local(o).optimalBoundingBox(False).ZMax - _num(o.BaseProfileHeight)
        gaps = ()
        if hasattr(o, "xGridUnits"):
            nx, ny = int(_num(o.xGridUnits) + 1e-6), int(_num(o.yGridUnits) + 1e-6)
        else:
            nx, ny = int(round(_num(o.xTotalWidth) / px)), int(round(_num(o.yTotalWidth) / py))
            lay = getattr(getattr(o, "Proxy", None), "layout", None)
            if lay:
                on = [(i, j) for i, col in enumerate(lay) for j, c in enumerate(col) if c]
                i0, j0 = min(i for i, _ in on), min(j for _, j in on)
                on = {(i - i0, j - j0) for i, j in on}
                gaps = {(i, j) for i in range(nx) for j in range(ny)} - on
        corner = App.Vector(-_num(o.xLocationOffset), -_num(o.yLocationOffset), z)
        if not hasattr(o, "xGridUnits"):
            bb = _local(o).optimalBoundingBox(False)
            corner = App.Vector(bb.XMin, bb.YMin, z)
        pitch = px if abs(px - shapes.CELL) > abs(py - shapes.CELL) else py
        return Plate(_world(o).multiply(App.Placement(corner, App.Rotation())), nx, ny, pitch, gaps)
    m = _measure(o)
    if m is None:
        return None
    return Plate(_world(o).multiply(App.Placement(App.Vector(*m[:3]), App.Rotation())), m[3], m[4], gaps=m[5])


def inside(p, start, w, d):
    """Start cell, moved so that w x d cells stay on the plate if they can."""
    return tuple(max(0, min(s, n - k)) for s, n, k in ((start[0], p.nx, w), (start[1], p.ny, d)))


def free_spot(p, w, d, taken):
    """First start cell where w x d cells are free, or 0, 0."""
    for y in range(max(1, p.ny - d + 1)):
        for x in range(max(1, p.nx - w + 1)):
            cells = {(x + i, y + j) for i in range(w) for j in range(d)}
            if not cells & taken and not cells & p.gaps:
                return x, y
    return 0, 0
