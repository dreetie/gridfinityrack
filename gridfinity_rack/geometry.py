# -*- coding: utf-8 -*-
"""Geometry helpers. All sizes in mm."""
import math
import FreeCAD as App
import Part


def V(x, y, z=0.0):
    return App.Vector(x, y, z)


def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def rwire(w, d, r, z, cx=0.0, cy=0.0):
    """Closed rounded rectangle at height z. r = one radius, or four: front-left, front-right, back-right, back-left."""
    rs = [float(v) for v in (r if isinstance(r, (list, tuple)) else [r] * 4)]
    x0, x1, y0, y1 = cx - w / 2.0, cx + w / 2.0, cy - d / 2.0, cy + d / 2.0
    corners = [(x0, y0, 1, 1), (x1, y0, -1, 1), (x1, y1, -1, -1), (x0, y1, 1, -1)]
    pts = []     # per corner: entry point, middle of the arc, exit point
    for i, ((x, y, sx, sy), q) in enumerate(zip(corners, rs)):
        a, b = V(x, y + sy * q, z), V(x + sx * q, y, z)
        k = q * (1 - math.sqrt(0.5))
        m = V(x + sx * k, y + sy * k, z)
        pts.append((a, m, b) if i % 2 == 0 else (b, m, a))
    edges = []
    for i in range(4):
        a, m, b = pts[i]
        n = pts[(i + 1) % 4][0]
        if rs[i] > 1e-4:
            edges.append(Part.Arc(a, m, b).toShape())
        if (n - b).Length > 1e-4:
            edges.append(Part.makeLine(b, n))
    return Part.Wire(edges)


def rprism(w, d, r, z0, z1, cx=0.0, cy=0.0):
    return Part.Face(rwire(w, d, r, z0, cx, cy)).extrude(V(0, 0, z1 - z0))


def loft(w0, w1):
    return Part.makeLoft([w0, w1], True, True)


def poly(pts, direction):
    """Prism from a closed 3D polygon, extruded along a vector."""
    p = [V(*q) for q in pts]
    return Part.Face(Part.makePolygon(p + [p[0]])).extrude(V(*direction))


def poly_xy(pts, z0, z1):
    return poly([(x, y, z0) for x, y in pts], (0, 0, z1 - z0))


def poly_yz(pts, x0, x1):
    return poly([(x0, y, z) for y, z in pts], (x1 - x0, 0, 0))


def poly_xz(pts, y0, y1):
    return poly([(x, y0, z) for x, z in pts], (0, y1 - y0, 0))


def yz_plate(w, h, r, x0, x1, cy, cz):
    """Rounded rectangle in the YZ plane (w along Y, h along Z), extruded from x0 to x1."""
    s = rprism(w, h, r, 0, x1 - x0, cy, cz)
    s.rotate(V(0, 0, 0), V(1, 1, 1), 120)      # x->y, y->z, z->x
    s.translate(V(x0, 0, 0))
    return s


def mirrored(s, axis):
    return s.mirror(V(0, 0, 0), V(1, 0, 0) if axis == "x" else V(0, 1, 0))


def fuse(shapes):
    return shapes[0].fuse(shapes[1:]) if len(shapes) > 1 else shapes[0]


def steps(n, step):
    return [k * step for k in range(-n, n + 1)]


def both(shapes, axis):
    """The shapes and their mirror images."""
    return list(shapes) + [mirrored(s, axis) for s in shapes]


def wire(pts, z):
    p = [V(x, y, z) for x, y in pts]
    return Part.makePolygon(p + [p[0]])


def one(s):
    return s.Solids[0] if s.ShapeType == "Compound" and len(s.Solids) == 1 else s
