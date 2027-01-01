# -*- coding: utf-8 -*-
"""The parametric objects: Rack > Level > Level ..., plus LoosePart, PrintSet and TestSet.

Each level points to what it stands on (StandsOn), so a change below moves everything above it.
The classes live in this module, so a saved file finds them again without running anything first.
Property names, groups and descriptions are English here; the interface shows them translated (see i18n.py).
"""
import math
import FreeCAD as App
import Part
from . import output, plate, shapes, stops
from .i18n import T, every

RESULT = "Rack result"


# ------------------------------------------------------------------ helpers
def role(obj):
    p = getattr(obj, "Proxy", None)
    return getattr(p, "Type", None) if type(p).__module__ == __name__ else None


def rack_of(obj):
    """The rack that a level, loose part or set belongs to."""
    seen = 0
    while obj is not None and seen < 1000:
        r = role(obj)
        if r == "Rack":
            return obj
        obj = getattr(obj, "StandsOn", None) if r == "Level" else getattr(obj, "Rack", None)
        seen += 1
    return None


def of_rack(rack, kind):
    return [o for o in rack.Document.Objects if role(o) == kind and rack_of(o) == rack]


def of_doc(doc, kind):
    return [o for o in doc.Objects if role(o) == kind]


def levels_of(rack):
    """Levels of a rack, lowest first."""
    levels, out, below = of_rack(rack, "Level"), [], rack
    while True:
        up = [o for o in levels if o.StandsOn == below and o not in out]
        if not up:
            return out
        out.append(up[0])
        below = up[0]


def extras_of(rack):
    """Loose parts that go along in the print file of the rack."""
    return [o for o in of_rack(rack, "LoosePart") if o.PrintWithRack]


def cells_on_plate(rack):
    """Cells that the rack covers in X and Y of its baseplate."""
    w, d = rack.CellsWide, rack.CellsDeep
    return (d, w) if rack.Turned else (w, d)


def taken_cells(racks):
    """Cells of the plate that these racks cover."""
    out = set()
    for r in racks:
        w, d = cells_on_plate(r)
        out |= {(r.StartX + i, r.StartY + j) for i in range(w) for j in range(d)}
    return out


def settings(obj):
    """The dict S of shapes.py. A loose part has its own cells; its clicks are those of its rack if it has one."""
    fits = rack_of(obj) or obj
    S = {"cells_x": obj.CellsWide, "cells_y": obj.CellsDeep}
    for prop, name, _, _, lo, hi, _, _ in shapes.FITS:
        S[name] = round(min(hi, max(lo, float(getattr(fits, prop)))), 4)
    return S


# ------------------------------------------------------------------ the user's own objects
# A level never moves an object of the user. It shows an App::Link of it, whose placement is an expression that points to
# the level. So the object follows its level in every recompute, whatever container or attachment the original has.
def world(o):
    """Placement of an object in the document, also inside a Part or Body."""
    up = o.getParentGeoFeatureGroup()
    return world(up).multiply(o.Placement) if up is not None else o.Placement.copy()


def shape_of(o):
    """Shape of an object (a Part, Body and link too) in the axes of the document, or None."""
    try:
        s = Part.getShape(o)
        if s.isNull() or not s.Faces:
            return None
        s = s.copy()
        s.Placement = world(o).multiply(o.Placement.inverse()).multiply(s.Placement)
        return s
    except Exception:
        return None


def is_ours(o):
    """Is this a link that a level made?"""
    return hasattr(o, "RackLevel")


def usable(o):
    """Can this object of the user stand on a level?"""
    return role(o) is None and not is_ours(o) and hasattr(o, "Placement") and not plate.is_plate(o) \
        and not o.isDerivedFrom("App::OriginFeature") and not o.isDerivedFrom("Sketcher::SketchObject") \
        and shape_of(o) is not None


def whole(o):
    """The complete thing that a clicked object is part of: its Body, and the Part around that, unless a rack or a
    baseplate is in there too."""
    while True:
        up = o.getParentGeoFeatureGroup()
        if up is None or any(role(x) or plate.is_plate(x) for x in up.OutListRecursive):
            return o
        o = up


def pick(objs):
    """The objects that someone means by what is selected."""
    out = []
    for o in objs:
        if is_ours(o):
            o = o.LinkedObject
        if o is None or role(o):
            continue
        if o.isDerivedFrom("App::DocumentObjectGroup") and not hasattr(o, "Placement"):
            found = pick(o.Group)
        else:
            o = whole(o)
            found = [o] if usable(o) else []
        out += [x for x in found if x not in out]
    return out


def candidates(doc):
    """Everything in the document that can stand on a level: whole things, not the pieces of a cut or fusion."""
    def piece(o):
        return any(p.isDerivedFrom("Part::Feature") and not role(p) for p in o.InList)
    return [o for o in doc.Objects if hasattr(o, "Placement") and whole(o) == o and not piece(o) and usable(o)]


def own_objects(level):
    return [o for o in level.OwnObjects if shape_of(o) is not None]


def _box(objs, turn):
    """Box around objects after a turn about Z."""
    bb, rot = None, App.Placement(App.Vector(), App.Rotation(App.Vector(0, 0, 1), turn))
    for o in objs:
        s = shape_of(o)
        s.Placement = rot.multiply(s.Placement)
        b = s.optimalBoundingBox(False)
        bb = App.BoundBox(b) if bb is None else bb.united(b)
    return bb


def _straight(objs):
    """Smallest turn about Z that sets the axes of the first object straight."""
    rot = world(objs[0]).Rotation
    x = rot.multVec(App.Vector(1, 0, 0))
    if abs(x.z) > 0.7:
        x = rot.multVec(App.Vector(0, 1, 0))
    yaw = math.degrees(math.atan2(x.y, x.x))
    a = 90 * round(yaw / 90) - yaw
    return a if abs(a) > 1e-6 else 0.0


def stand(objs, S):
    """How objects stand on a level: (width, depth, height), and the placement that puts them in the middle with their
    underside at 0. They keep the direction they were made in, unless they only fit after a quarter turn."""
    a = _straight(objs)
    bb = _box(objs, a)
    if not shapes.fits(bb.XLength, bb.YLength, S) and shapes.fits(bb.YLength, bb.XLength, S):
        a += 90
        bb = _box(objs, a)
    to = App.Placement(App.Vector(-(bb.XMin + bb.XMax) / 2, -(bb.YMin + bb.YMax) / 2, -bb.ZMin),
                       App.Rotation(App.Vector(0, 0, 1), a))
    return tuple(round(v, 3) for v in (bb.XLength, bb.YLength, bb.ZLength)), to


def show(o, on):
    if App.GuiUp and o.ViewObject is not None and o.ViewObject.Visibility != on:
        o.ViewObject.Visibility = on


def sync_links(level, objs=None):
    """Give a level one link per object, and hide the originals while a link stands in for them."""
    doc, old = level.Document, list(level.OwnObjects)
    if objs is not None and old != list(objs):
        level.OwnObjects = list(objs)
    objs = [] if is_grid(level) else own_objects(level)
    links = [x for x in level.ObjectLinks if x is not None]
    for x in links[len(objs):]:
        doc.removeObject(x.Name)
    links = links[:len(objs)]
    short = len(objs) - len(level.ObjectPlacements)
    if short > 0:                               # the expression below needs something to point at
        level.ObjectPlacements = list(level.ObjectPlacements) + [App.Placement()] * short
    for i, o in enumerate(objs):
        if i == len(links):
            x = doc.addObject("App::Link", "InRack")
            x.addProperty("App::PropertyLinkHidden", "RackLevel", "Object in the level", "The level that placed this copy")
            links.append(x)
        x = links[i]
        if x.LinkedObject != o:
            x.LinkedObject = o
            x.Label = T("%s in rack", o.Label)
        x.RackLevel = level
        x.setExpression("Placement", "%s.ObjectPlacements[%d]" % (level.Name, i))
        show(o, False)
    if list(level.ObjectLinks) != links:
        level.ObjectLinks = links
    in_use = [o for v in of_doc(doc, "Level") for o in v.OwnObjects if not is_grid(v)]
    for o in old:
        if o not in in_use:
            show(o, True)


def drop_links(level):
    """Before a level goes: remove its links and show the originals again."""
    sync_links(level, [])


# the parts of a level that can be left out; the grid plate is a choice instead of the slats and stops
PIECES = ["EndPieces", "SideBeams", "Slats", "Stops", "Handles", "Posts"]
FILLINGS = ["Slats and stops", "Grid plate (new, not tested yet)"]
CHOICES = {"Filling": FILLINGS, "PartKind": list(shapes.LOOSE)}


def is_grid(level):
    return level.Filling == FILLINGS[1]


def plan(level):
    """What a level is made of: sizes, height, places and warnings."""
    S = settings(rack_of(level))
    grid, objs, warn, to = is_grid(level), own_objects(level), [], None
    u = level.HeightU
    exact = not grid and bool(objs or level.ExactSize)
    top = has_top_grid(level)
    if exact:
        size, to = stand(objs, S) if objs else (tuple(
            getattr(level, n).Value for n in ("ObjectWidth", "ObjectDepth", "ObjectHeight")), None)
        if min(size) <= 0:
            raise ValueError(T("give a width, depth and height above 0"))
        need = shapes.units_for(size[2], top)
        u = max(u, need)
        if need > shapes.MAX_U:
            warn.append(T("%g mm is too high: a level goes up to %dU", size[2], shapes.MAX_U))
    else:
        u = max(u, shapes.MIN_U + shapes.TOP_U * top)
        size = shapes.largest(S, u, top=top)
    fit = shapes.fit_object(size[0], size[1], S)
    have = [n for n in PIECES if getattr(level, n)]
    if grid:
        have = [n for n in have if n not in ("Slats", "Stops")] + ["GridPlate"]
    elif exact:
        warn += fit["warn"]
    if not level.HasLevelAbove:
        have = [n for n in have if n != "Posts"] + (["Posts", "TopGrid"] if top else [])
    return dict(S=S, grid=grid, exact=exact, size=size, u=u, fit=fit, have=have, warn=warn, top=top, objs=objs, to=to)


def has_top_grid(level):
    """Does the grid over the whole top stand on this level? Only a rack with one side beam front and back can have it."""
    rack = rack_of(level)
    return bool(rack.TopGrid) and rack.CellsWide <= shapes.MAX_BAY and not level.HasLevelAbove


def top_grid_units(rack):
    """How high the cells of the grid on top lie above those of the baseplate, in U. None without that grid."""
    levels = levels_of(rack)
    if not levels or not has_top_grid(levels[-1]):
        return None
    return sum(v.ActualU for v in levels) + shapes.TOP_FLOOR


def put(obj, name, value):
    if getattr(obj, name) != value:
        setattr(obj, name, value)


# ------------------------------------------------------------------ document objects
SHAPE_VERSION = 7          # raise this when a part gets another shape


class _Proxy:
    Type = ""

    def __init__(self, obj):
        obj.Proxy = self
        self.props(obj)
        self.add(obj, "Integer", "ShapeVersion", RESULT, "Internal", SHAPE_VERSION, hidden=True)

    def add(self, obj, kind, name, group, doc, value=None, readonly=False, hidden=False):
        """Add a property if it is missing, so files of an older version pick up new ones."""
        if name in obj.PropertiesList:
            obj.setGroupOfProperty(name, group)
            obj.setDocumentationOfProperty(name, doc)
            return
        obj.addProperty("App::Property" + kind, name, group, doc)
        if value is not None:
            setattr(obj, name, value)
        if readonly or hidden:
            obj.setEditorMode(name, 2 if hidden else 1)

    def add_choice(self, obj, name, group, doc, value):
        new = name not in obj.PropertiesList
        self.add(obj, "Enumeration", name, group, doc, CHOICES.get(name, shapes.SIDES))
        if new:
            setattr(obj, name, value)

    def add_fits(self, obj):
        for prop, _, label, val, lo, hi, step, _ in shapes.FITS:
            self.add(obj, "FloatConstraint", prop, "Rack clicks", label, (val, lo, hi, step))
        if "StopType" in obj.PropertiesList:    # until version 3.6 the stops clicked, in four kinds that had more play
            obj.removeProperty("StopType")
            obj.StopPlay = (stops.FITS[0][3], *stops.FITS[0][4:7])
        elif "StopPlay" in obj.PropertiesList and 0 < getattr(obj, "ShapeVersion", 0) < 7 and abs(obj.StopPlay - 0.1) < 1e-6:
            obj.StopPlay = stops.FITS[0][3]     # 0.1 mm, the value of 3.7.0 and 3.7.1, was too tight in print

    def props(self, obj):
        pass

    def restored(self, obj):
        """Bring an object from a file up to date."""
        self.props(obj)
        # shapes that changed since the file was saved are redrawn at the next recompute
        if "ShapeVersion" not in obj.PropertiesList:
            self.add(obj, "Integer", "ShapeVersion", RESULT, "Internal", 0, hidden=True)

    def onDocumentRestored(self, obj):
        self.restored(obj)

    def mustExecute(self, obj):
        return getattr(obj, "ShapeVersion", SHAPE_VERSION) != SHAPE_VERSION

    def dumps(self):
        return None

    def loads(self, state):
        return None


class Rack(_Proxy):
    Type = "Rack"

    def props(self, obj):
        a = self.add
        a(obj, "IntegerConstraint", "CellsWide", "Rack size", "Width in cells of 42 mm", (6, *shapes.CELLS_X, 1))
        a(obj, "IntegerConstraint", "CellsDeep", "Rack size", "Depth in cells of 42 mm", (3, *shapes.CELLS_Y, 1))
        a(obj, "LinkGlobal", "Baseplate", "Rack size", "Your baseplate; the rack follows its place")
        a(obj, "IntegerConstraint", "StartX", "Rack size", "First cell in X on your baseplate", (0, 0, 100, 1))
        a(obj, "IntegerConstraint", "StartY", "Rack size", "First cell in Y on your baseplate", (0, 0, 100, 1))
        a(obj, "Bool", "Turned", "Rack size", "The rack stands a quarter turned on your baseplate", False)
        self.add_fits(obj)
        a(obj, "Bool", "Feet", "Rack parts", "Show and print this part", True)
        a(obj, "Bool", "TopGrid", "Rack parts", "A grid over the whole top, on 4 extra posts. Up to 6 cells wide", False)
        a(obj, "Bool", "ShowLargestGrid", "Rack display", "Show the largest grid that fits in every level", False)
        a(obj, "Bool", "ShowFreeSpace", "Rack display", "Show the room for things in every level as a grey block", True)
        a(obj, "StringList", "Info", RESULT, "Messages", readonly=True)
        # only for the tree: a hidden link makes no dependency, so there is no loop with the levels
        a(obj, "LinkListHidden", "TreeItems", RESULT, "Internal", hidden=True)
        a(obj, "IntegerList", "FaceColours", RESULT, "Internal", hidden=True)

    def execute(self, obj):
        obj.ShapeVersion = SHAPE_VERSION
        S = settings(obj)
        p = plate.read(obj.Baseplate)
        info = []
        if p is not None and p.usable:
            w, d = cells_on_plate(obj)
            x, y = plate.inside(p, (obj.StartX, obj.StartY), w, d)
            to = p.frame.multiply(App.Placement(App.Vector((x + w / 2.0) * shapes.CELL, (y + d / 2.0) * shapes.CELL, 0),
                                                App.Rotation(App.Vector(0, 0, 1), 90 if obj.Turned else 0)))
            if not obj.Placement.isSame(to, 1e-7):
                obj.Placement = to
            if w > p.nx or d > p.ny:
                info.append(T("Your baseplate has %d x %d cells, so this rack of %d x %d sticks out", p.nx, p.ny, w, d))
            elif any((x + i, y + j) in p.gaps for i in (0, w - 1) for j in (0, d - 1)):
                info.append(T("Your baseplate has no cell under one corner of the rack"))
        elif p is not None:
            info.append(T("The cells of this baseplate are %g mm. The rack only fits cells of 42 mm", p.pitch))
        shape, faces = shapes.compound(shapes.base_parts(S)) if obj.Feet else (Part.Shape(), [])
        obj.FaceColours = faces
        pl = obj.Placement
        obj.Shape = shape
        obj.Placement = pl
        obj.Info = info


class Level(_Proxy):
    Type = "Level"

    def props(self, obj):
        a = self.add
        a(obj, "Link", "StandsOn", "Level place", "What this level stands on", readonly=True)
        a(obj, "Integer", "LevelNumber", "Level place", "1 is the lowest", 1, readonly=True)
        a(obj, "Bool", "HasLevelAbove", "Level place", "Another level stands on this one", False, readonly=True)
        a(obj, "IntegerConstraint", "HeightU", "Rack size", "Height in steps of 7 mm", (9, shapes.MIN_U, shapes.MAX_U, 1))
        self.add_choice(obj, "Filling", "Rack size", "What goes in the frame", FILLINGS[0])
        a(obj, "Bool", "ExactSize", "Object in the level", "Put slats and stops at the size below, otherwise at the largest that fits",
          False)
        a(obj, "Length", "ObjectWidth", "Object in the level", "Size in X, with an exact size", 150.0)
        a(obj, "Length", "ObjectDepth", "Object in the level", "Size in Y, with an exact size", 80.0)
        a(obj, "Length", "ObjectHeight", "Object in the level", "Size in Z, with an exact size", 40.0)
        if obj.getTypeIdOfProperty("OwnObjects") == "App::PropertyLinkList" if "OwnObjects" in obj.PropertiesList else False:
            mine = list(obj.OwnObjects)             # until version 3 it couldn't point inside a Part
            obj.removeProperty("OwnObjects")
            a(obj, "LinkListGlobal", "OwnObjects", "Object in the level", "", mine)
        a(obj, "LinkListGlobal", "OwnObjects", "Object in the level", "Your own objects; their size counts then")
        a(obj, "LinkListHidden", "ObjectLinks", RESULT, "Internal", hidden=True)
        a(obj, "PlacementList", "ObjectPlacements", RESULT, "Internal", hidden=True)
        for n in PIECES:
            a(obj, "Bool", n, "Rack parts", "Show and print this part", True)
        a(obj, "Integer", "ActualU", RESULT, "Height in steps of 7 mm", 0, readonly=True)
        a(obj, "StringList", "Info", RESULT, "Messages", readonly=True)
        a(obj, "String", "LargestGrid", RESULT, "Largest grid that fits in this level", "", readonly=True)
        a(obj, "VectorList", "Block", RESULT, "Internal", hidden=True)
        a(obj, "IntegerList", "GridMarks", RESULT, "Internal", hidden=True)
        a(obj, "IntegerList", "FaceColours", RESULT, "Internal", hidden=True)
        obj.setEditorMode("Placement", 1)

    def execute(self, obj):
        obj.ShapeVersion = SHAPE_VERSION
        rack = rack_of(obj)
        if rack is None:
            raise ValueError(T("this level doesn't stand on a rack"))
        p = plan(obj)
        S, u, (w, d, h) = p["S"], p["u"], p["size"]
        z = shapes.FRAME_Z if role(obj.StandsOn) == "Rack" else shapes.level_height(obj.StandsOn.ActualU)
        shape, faces = shapes.compound(shapes.level_parts(p["fit"], S, u, p["have"]))
        put(obj, "ActualU", u)
        nx, ny = shapes.max_grid(S["cells_x"], S["cells_y"])
        bins, mid = u - shapes.GRID_U - shapes.TOP_U * p["top"], shapes.middles(S["cells_x"])
        put(obj, "LargestGrid", T("%s, with bins up to %dU high", shapes.grid_text(S["cells_x"], S["cells_y"]), bins))
        obj.GridMarks = [nx, ny, int(mid[0])] if rack.ShowLargestGrid else []
        obj.FaceColours = faces
        if p["grid"]:
            x, y = nx * shapes.CELL / 2 - 0.25, ny * shapes.CELL / 2 - 0.25
            block = [(m, x, y, shapes.GRID_Z + 0.05, shapes.GRID_Z + bins * shapes.UNIT) for m in mid]
        else:
            block = [] if p["objs"] else [(p["fit"]["x"], w / 2, d / 2, shapes.OBJ_Z, shapes.OBJ_Z + h)]
        block = block if rack.ShowFreeSpace else []
        obj.Block = [v for m, x, y, z0, z1 in block for v in (App.Vector(m - x, -y, z0), App.Vector(m + x, y, z1))]
        obj.Shape = shape
        obj.Placement = obj.StandsOn.Placement.multiply(App.Placement(App.Vector(0, 0, z), App.Rotation()))
        lift = App.Placement(App.Vector(p["fit"]["x"], 0, shapes.OBJ_Z), App.Rotation())
        obj.ObjectPlacements = [obj.Placement.multiply(lift).multiply(p["to"]).multiply(world(o)) for o in p["objs"]] \
            if p["to"] else []
        spare = len(obj.ObjectLinks) - len(obj.ObjectPlacements)
        if spare > 0:                           # an object was deleted; its link goes when the form opens
            obj.ObjectPlacements = list(obj.ObjectPlacements) + [App.Placement()] * spare
        obj.Info = p["warn"] + about(obj, p)


def about(level, p):
    """What fits in a level, or how it holds its object, in a line or two."""
    S, u = p["S"], p["u"]
    if p["grid"]:
        return [T("Room for %s", level.LargestGrid)]
    if p["exact"]:
        if "Stops" not in p["have"] or not shapes.fits(p["size"][0], p["size"][1], S):
            return []
        corner = {"standard": "4 corner stops: they hold your object by its corners",
                  "large": "4 large corner stops: they hold your object by its corners, close to the edge of the rack"}
        return [T(corner[p["fit"]["corner"]]) if p["fit"]["corner"]
                else shapes.why_no_corners(p["size"][0], p["size"][1], S)]
    top = "" if level.HasLevelAbove or p["top"] else T(". On top it may be higher")
    stop = [T("4 side stops, because something this large fills the whole frame. For corner stops, choose one object made to "
              "measure")] if "Stops" in p["have"] and not p["fit"]["corner"] else []
    a = shapes.largest(S, u, top=p["top"])
    if shapes.bays(S["cells_x"])[1]:
        b = shapes.largest(S, u, half=True)
        return [T("%d x %d x %d mm fits across the middle, or %d x %d x %d mm in one half", *(a + b)) + top] + stop
    return [T("%d x %d x %d mm fits in it", *a) + top] + stop


class LoosePart(_Proxy):
    """One kind of part, a number of times, lying flat as it is printed. Works with and without a rack."""
    Type = "LoosePart"

    def props(self, obj):
        a = self.add
        a(obj, "Link", "Rack", "Loose part", "The rack that this fits; it takes over its clicks", readonly=True)
        self.add_choice(obj, "PartKind", "Loose part", "Which part", "Post")
        a(obj, "IntegerConstraint", "CellsWide", "Loose part", "Length in cells of 42 mm", (6, shapes.CELLS_X[0], shapes.MAX_BAY, 1))
        a(obj, "IntegerConstraint", "CellsDeep", "Loose part", "Depth in cells of 42 mm", (3, *shapes.CELLS_Y, 1))
        a(obj, "IntegerConstraint", "HeightU", "Loose part", "Height in steps of 7 mm", (9, shapes.MIN_U, shapes.MAX_U, 1))
        self.add_choice(obj, "StopSide", "Loose part", "Left or right, seen from the handle", shapes.SIDES[0])
        a(obj, "IntegerConstraint", "PieceCount", "Loose part", "How many of them", (1, 1, 200, 1))
        a(obj, "Bool", "PrintWithRack", "Loose part", "Goes along in the print file of the rack", False)
        self.add_fits(obj)
        a(obj, "IntegerList", "FaceColours", RESULT, "Internal", hidden=True)

    def restored(self, obj):
        super().restored(obj)
        if obj.Placement.Base.Length > FAR:    # version 3.1 could lose a part at 1e100 mm
            obj.Placement = App.Placement()
            put_beside(obj)

    def execute(self, obj):
        obj.ShapeVersion = SHAPE_VERSION
        by, fits, _ = shapes.LOOSE[obj.PartKind]
        rack = rack_of(obj)
        # only show the properties that this part listens to
        shown = {"CellsWide": "beam" in by, "CellsDeep": "depth" in by, "HeightU": "height" in by, "StopSide": "side" in by,
                 "PrintWithRack": rack is not None}
        shown.update({f[0]: f[0] in fits and rack is None for f in shapes.FITS})
        for name, on in shown.items():
            obj.setEditorMode(name, 0 if on else 2)
        flat = output.layout(loose_keys(obj))
        obj.FaceColours = [v for key, s in flat for v in (len(s.Faces), 1 if shapes.is_orange(key) else 0)]
        pl = obj.Placement
        obj.Shape = Part.makeCompound([s for _, s in flat])
        obj.Placement = pl


def loose_keys(obj):
    return shapes.loose_keys(obj.PartKind, settings(obj), obj.HeightU, obj.PieceCount, obj.StopSide)


def copy_cells(part, rack):
    """Give a loose part the size of a rack. A wide rack has two side beams in a row."""
    put(part, "CellsWide", shapes.bays(rack.CellsWide)[0])
    put(part, "CellsDeep", rack.CellsDeep)


def loose_label(obj, T=T):
    """For example: 4 x post 9U."""
    by, name = shapes.LOOSE[obj.PartKind][0], T(obj.PartKind)
    size = {"height": " %dU" % obj.HeightU, "beam": " " + T("%d cells", obj.CellsWide), "depth": " " + T("%d deep", obj.CellsDeep),
            "beam depth": " %d x %d" % (obj.CellsWide - 1, obj.CellsDeep - 1),
            "beam depth full": " %d x %d" % (obj.CellsWide, obj.CellsDeep),
            "side": "" if obj.StopSide == shapes.SIDES[0] else " " + T(obj.StopSide.lower())}.get(by, "")
    return "%d x %s%s" % (obj.PieceCount, name[0].lower() + name[1:], size)


class _Set(_Proxy):
    def props(self, obj):
        a = self.add
        a(obj, "Link", "Rack", "Rack print", "The rack that this belongs to", readonly=True)
        a(obj, "LinkList", "Contents", "Rack print", "Levels and loose parts", readonly=True)
        a(obj, "StringList", "PartsList", RESULT, "What you print (the weight is an estimate)", readonly=True)
        a(obj, "Float", "TotalGrams", RESULT, "Estimated weight in PETG", 0.0, readonly=True)
        a(obj, "IntegerList", "FaceColours", RESULT, "Internal", hidden=True)

    def execute(self, obj):
        obj.ShapeVersion = SHAPE_VERSION
        keys = self.keys(obj)
        pl = obj.Placement
        flat = output.layout(keys)
        obj.PartsList, obj.TotalGrams = output.parts_text(keys)
        obj.FaceColours = [v for key, s in flat for v in (len(s.Faces), 1 if shapes.is_orange(key) else 0)]
        obj.Shape = Part.makeCompound([s for _, s in flat]) if flat else Part.Shape()
        obj.Placement = pl


class PrintSet(_Set):
    Type = "PrintSet"

    def props(self, obj):
        super().props(obj)
        self.add(obj, "StringList", "LeftOut", RESULT, "Internal", hidden=True)

    def keys(self, obj):
        """Parts of the rack, without what LeftOut names: levels by their name, and FEET, TOP and EXTRAS."""
        S, out = settings(obj.Rack), obj.LeftOut
        keys = [k for k, _, _ in shapes.base_parts(S)] if obj.Rack.Feet and FEET not in out else []
        for level in levels_of(obj.Rack):
            p = plan(level)
            keys += [k for k, _, _ in shapes.level_parts(p["fit"], S, p["u"], p["have"])
                     if (TOP if k[0] == "top" else level.Name) not in out]
        for o in extras_of(obj.Rack) if EXTRAS not in out else []:
            keys += loose_keys(o)
        return keys


FEET, TOP, EXTRAS = "feet", "top grid", "loose parts"       # with small letters, so they never equal the name of a level


class TestSet(_Set):
    Type = "TestSet"

    def keys(self, obj):
        return shapes.test_parts(settings(obj.Rack), any(is_grid(v) for v in levels_of(obj.Rack)),
                                 obj.Rack.CellsWide > shapes.MAX_BAY)


# ------------------------------------------------------------------ making and rearranging
def _new(doc, name, label, cls, visible=True):
    obj = doc.addObject("Part::FeaturePython", name)
    cls(obj)
    obj.Label = label
    if App.GuiUp:
        from . import view
        view.RackView(obj.ViewObject)
        obj.ViewObject.ShapeColor = shapes.LIGHT
        obj.ViewObject.Visibility = visible
    return obj


def make_rack(doc, nx=None, ny=3, baseplate=None):
    obj = _new(doc, "Rack", T("Rack"), Rack)
    p = plate.read(baseplate)
    others = [o for o in of_doc(doc, "Rack") if o != obj]
    beside = [o for o in others if o.Baseplate == baseplate]
    if nx is None:
        nx = 6
        if p is not None and p.usable:                   # as wide as the plate allows, at most one beam
            obj.Turned = p.nx < shapes.CELLS_X[0] <= p.ny
            nx = max(shapes.CELLS_X[0], min(shapes.MAX_BAY, p.ny if obj.Turned else p.nx))
    obj.CellsWide, obj.CellsDeep = nx, ny
    obj.Baseplate = baseplate
    if p is not None and p.usable:
        obj.StartX, obj.StartY = plate.free_spot(p, *cells_on_plate(obj), taken_cells(beside))
    elif others:
        right = max(o.Placement.Base.x + o.CellsWide * 21 for o in others)
        gap = 0 if any(o.TopGrid for o in others) else 42       # with a grid on top it stands against the other one
        obj.Placement.Base = App.Vector(right + gap + nx * 21, 0, 0)
    return obj


def make_level(rack, u=None, size=None, objs=()):
    """New level on top. Without sizes it takes over the choices of the level below it."""
    levels = levels_of(rack)
    obj = _new(rack.Document, "Level", T("Level"), Level)
    if levels:
        for n in ["HeightU", "Filling"] + PIECES:
            setattr(obj, n, getattr(levels[-1], n))
        if has_top_grid(levels[-1]):         # the grid moves up to the new level, so the old one no longer needs room for it
            levels[-1].HeightU = max(shapes.MIN_U, levels[-1].HeightU - shapes.TOP_U)
    if u:
        obj.HeightU = u
    if size:
        obj.ExactSize = True
        obj.ObjectWidth, obj.ObjectDepth, obj.ObjectHeight = size
    if objs:
        obj.Filling = FILLINGS[0]
    restack(rack, levels + [obj])
    sync_links(obj, objs)
    return obj


def make_loose(doc, source=None, kind="Post", n=None):
    """A loose part. source: a rack, or a level of it, whose sizes it copies."""
    obj = _new(doc, "LoosePart", T("Loose part"), LoosePart)
    rack = rack_of(source)
    if rack is not None:
        obj.Rack = rack
        copy_cells(obj, rack)
        levels = levels_of(rack)
        level = source if role(source) == "Level" else (levels[0] if levels else None)
        if level is not None:
            obj.HeightU = level.ActualU or level.HeightU
    obj.PartKind = kind
    obj.PieceCount = n or per_level(obj)
    obj.Label = loose_label(obj)
    if rack is not None:
        sync(rack)
    return obj


FAR = 1e5            # mm. Origin and datum planes claim to be 1e100 mm large, which is never the size of a thing


def _bounds(o):
    """Box around one thing, or None if there is nothing to bump into."""
    s = o.Shape if role(o) else shape_of(o)
    if s is None or s.isNull() or not s.Solids:
        return None
    b = s.BoundBox
    return b if max(abs(v) for v in (b.XMin, b.YMin, b.ZMin, b.XMax, b.YMax, b.ZMax)) < FAR else None


def around(rack):
    """Box around a rack with all its levels and its baseplate."""
    out = None
    for o in [rack] + levels_of(rack) + ([rack.Baseplate] if rack.Baseplate else []):
        b = _bounds(o)
        if b is not None:
            out = App.BoundBox(b) if out is None else out.united(b)
    return out


def put_beside(obj):
    """Lay a loose part or print set on the ground, to the right of its rack and baseplate and clear of what is visible."""
    s = obj.Shape.copy()
    s.Placement = App.Placement()
    if s.isNull() or not s.Faces:
        return
    size, others, rack = s.BoundBox, [], rack_of(obj)
    for o in obj.Document.Objects:
        if o != obj and hasattr(o, "Placement") and (role(o) or whole(o) == o) \
                and (not App.GuiUp or o.ViewObject is not None and o.ViewObject.Visibility):
            b = _bounds(o)
            if b is not None:
                others.append(b)
    home = around(rack) if rack is not None else None
    x, y, z = 0.0, 0.0, 0.0
    if home is not None:
        x, y, z = home.XMax + 30, home.YMin, home.ZMin
    elif others:
        x, y = max(b.XMax for b in others) + 30, min(b.YMin for b in others)
    while True:
        hit = [b.XMax for b in others if b.XMin < x + size.XMax + 10 and b.XMax > x - 10
               and b.YMin < y + size.YMax + 10 and b.YMax > y + size.YMin - 10]
        if not hit:
            break
        x = max(hit) + 30
    to = App.Placement(App.Vector(x, y, z), App.Rotation())
    if not obj.Placement.isSame(to, 1e-6):
        obj.Placement = to


def per_level(obj):
    """How many of this part one level needs; for a foot: a whole rack."""
    rack = rack_of(obj)
    return shapes.LOOSE[obj.PartKind][2][1 if rack is not None and rack.CellsWide > shapes.MAX_BAY else 0] \
        or shapes.LOOSE[obj.PartKind][2][1]


def make_set(rack, cls):
    """The print set or test set of a rack; there is one of each."""
    have = of_rack(rack, cls.Type)
    if have:
        return have[0]
    obj = _new(rack.Document, cls.Type, T({"PrintSet": "Print set", "TestSet": "Test set"}[cls.Type]), cls, visible=False)
    obj.Rack = rack
    sync(rack)
    return obj


def sync(rack):
    """Tell the print set what is in the rack, so it recalculates after a change."""
    content = levels_of(rack) + of_rack(rack, "LoosePart")
    sets = of_rack(rack, "PrintSet") + of_rack(rack, "TestSet")
    for s in sets:
        if list(s.Contents) != content:
            s.Contents = content
    if list(rack.TreeItems) != content + sets:
        rack.TreeItems = content + sets


def _auto_label(label):
    """Is this a name that the workbench gave a level itself, in any language?"""
    return any(label == w or label.startswith(w + " ") and label[len(w):].strip().isdigit() for w in every("Level"))


def _level_word(levels):
    """What the levels of this rack are called: a rack keeps the language it was made in."""
    for level in levels:
        for w in every("Level"):
            if level.Label.startswith(w + " ") and _auto_label(level.Label):
                return w
    return T("Level")


def restack(rack, levels):
    """Stack the levels in this order."""
    if any(a.StandsOn != b for a, b in zip(levels, [rack] + levels[:-1])):
        for level in levels:               # first loosen all, so there is never a loop
            put(level, "StandsOn", None)
    below, word = rack, _level_word(levels)
    for i, level in enumerate(levels):
        put(level, "StandsOn", below)
        put(level, "HasLevelAbove", i < len(levels) - 1)
        put(level, "LevelNumber", i + 1)
        if _auto_label(level.Label):
            label = "%s %d" % (word, i + 1)
            if level.Label != label:
                for o in levels:           # FreeCAD refuses double labels, so free the name first
                    if o is not level and o.Label == label:
                        o.Label = word
                level.Label = label
        below = level
    sync(rack)


def close_gap(level):
    """Restack the rest before a level is deleted."""
    rack = rack_of(level)
    if rack is not None:
        if _auto_label(level.Label):
            level.Label = T("Level (gone)")     # free its name for the level that takes its place
        restack(rack, [o for o in levels_of(rack) if o != level])


def dependents(rack):
    """What goes when a rack is deleted, top level first. Loose parts that aren't printed with it stay, with its clicks."""
    for part in of_rack(rack, "LoosePart"):
        if not part.PrintWithRack:
            for prop in [f[0] for f in shapes.FITS]:
                setattr(part, prop, getattr(rack, prop))
            part.Rack = None
    return list(reversed(levels_of(rack) + of_rack(rack, "LoosePart") + of_rack(rack, "PrintSet") + of_rack(rack, "TestSet")))


def delete(obj):
    """Delete a level, loose part, set, or a whole rack."""
    doc, rack, r = obj.Document, rack_of(obj), role(obj)
    for level in [obj] if r == "Level" else levels_of(obj) if r == "Rack" else []:
        drop_links(level)
    if r == "Level":
        close_gap(obj)
    elif r == "Rack":
        for child in dependents(obj):
            doc.removeObject(child.Name)
    doc.removeObject(obj.Name)
    if r != "Rack" and rack is not None:
        sync(rack)


def move_level(level, step):
    rack = rack_of(level)
    levels = levels_of(rack)
    i = levels.index(level)
    j = i + step
    if not 0 <= j < len(levels):
        return False
    levels[i], levels[j] = levels[j], levels[i]
    restack(rack, levels)
    return True


def turn(rack):
    """Turn the rack a quarter on its plate. What stands in it follows by itself."""
    rack.Turned = not rack.Turned


def part_keys(obj):
    """Part keys of a print set, test set or loose part, for export."""
    return loose_keys(obj) if role(obj) == "LoosePart" else obj.Proxy.keys(obj)
