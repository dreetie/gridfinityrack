# -*- coding: utf-8 -*-
"""Flat layout for printing, parts list, and export to 3MF or STL."""
import math
import zipfile
from xml.sax.saxutils import quoteattr
import FreeCAD as App
import MeshPart
from . import shapes
from .i18n import T

EPS = 1e-6
GAP = 6.0


def flat_shape(key):
    """Part in print orientation, standing on z = 0 with its corner at the origin."""
    s = shapes.part_shape(key)
    for axis, angle in shapes.flat_turns(key):
        s.rotate(App.Vector(), App.Vector(*axis), angle)
    bb = s.BoundBox
    s.translate(App.Vector(-bb.XMin, -bb.YMin, -bb.ZMin))
    return s


def layout(keys):
    """Every part flat, side by side: a list of (key, shape). How they go on the printer is up to the slicer."""
    items = []
    for key in keys:
        s = flat_shape(key)
        bb = s.optimalBoundingBox(False)
        if bb.YLength > bb.XLength + EPS:
            s.rotate(App.Vector(), App.Vector(0, 0, 1), 90)
            bb = s.optimalBoundingBox(False)
        s.translate(App.Vector(-bb.XMin, -bb.YMin, -bb.ZMin))
        items.append((bb.YLength, bb.XLength, key, s))
    if not items:
        return []
    items.sort(key=lambda t: (shapes.is_orange(t[2]), -t[0], -t[1]))
    wide = max(max(t[1] for t in items), 1.3 * math.sqrt(sum((t[0] + GAP) * (t[1] + GAP) for t in items)))
    out, x, y, row = [], 0.0, 0.0, 0.0
    for dy, dx, key, s in items:
        if x > 0 and x + dx > wide + EPS:
            x, y, row = 0.0, y + row + GAP, 0.0
        s.translate(App.Vector(x, y, 0))
        out.append((key, s))
        x += dx + GAP
        row = max(row, dy)
    return out


def grams(key):
    return shapes.part_shape(key).Volume / 1000.0 * shapes.GRAMS[key[0]]


def parts_list(keys):
    """(rows, total grams); a row is (count, name, grams each)."""
    rows = {}
    for k in sorted(keys, key=lambda k: (list(shapes.GRAMS).index(k[0]), shapes.part_name(k))):
        r = rows.setdefault(shapes.part_name(k), [0, shapes.part_name(k), grams(k)])
        r[0] += 1
    return list(rows.values()), round(sum(r[0] * r[2] for r in rows.values()), 1)


def parts_text(keys):
    rows, total = parts_list(keys)
    return [T("%dx %s: about %.1f g each", *r) for r in rows], total


def _mesh(shape):
    return MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.25, Relative=False)


def write_stl(path, plate):
    m = None
    for _, s in plate:
        part = _mesh(s)
        if m is None:
            m = part
        else:
            m.addMesh(part)
    m.write(path)


def write_3mf(path, plate):
    """Plain 3MF: one named object per part, with its shape and place. It holds no print settings on purpose, so the
    user's own profile counts for everything."""
    objs, items = [], []
    for oid, (key, shape) in enumerate(plate, 1):
        pts, tris = _mesh(shape).Topology
        objs.append('<object id="%d" name=%s type="model"><mesh><vertices>' % (oid, quoteattr(shapes.part_name(key)))
                    + "".join('<vertex x="%.5f" y="%.5f" z="%.5f"/>' % (p.x, p.y, p.z) for p in pts)
                    + "</vertices><triangles>" + "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(t) for t in tris)
                    + "</triangles></mesh></object>")
        items.append('<item objectid="%d"/>' % oid)
    head = '<?xml version="1.0" encoding="UTF-8"?>'
    model = (head + '<model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>'
             + "".join(objs) + "</resources><build>" + "".join(items) + "</build></model>")
    pack = "http://schemas.openxmlformats.org/package/2006/"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", head + '<Types xmlns="%scontent-types"><Default Extension="rels" ContentType='
                   '"application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType='
                   '"application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>' % pack)
        z.writestr("_rels/.rels", head + '<Relationships xmlns="%srelationships"><Relationship Id="model" Target='
                   '"/3D/3dmodel.model" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
                   '</Relationships>' % pack)
        z.writestr("3D/3dmodel.model", model)


def export(keys, path):
    """One file with every part as a separate object. The extension decides the format."""
    (write_stl if path.lower().endswith(".stl") else write_3mf)(path, layout(keys))
    return path
