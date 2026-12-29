# -*- coding: utf-8 -*-
"""How the objects look and behave in the 3D view and the tree."""
from . import icon, shapes
from .i18n import T


class RackView:
    def __init__(self, vobj):
        vobj.Proxy = self

    def attach(self, vobj):
        from pivy import coin
        self.Object = vobj.Object
        # see-through stand-in for an object that isn't modelled; it is never part of the shape or an export
        self.sw = coin.SoSwitch()
        self.sep = coin.SoSeparator()
        pick = coin.SoPickStyle()
        pick.style = coin.SoPickStyle.UNPICKABLE
        mat = coin.SoMaterial()
        mat.diffuseColor = (0.60, 0.64, 0.66)
        mat.transparency = 0.6
        self.sep.addChild(pick)
        self.sep.addChild(mat)
        self.sw.addChild(self.sep)
        self.sw.whichChild = -1
        vobj.RootNode.addChild(self.sw)
        # the largest Gridfinity grid that fits in a level, drawn on top of everything
        self.rsw = coin.SoSwitch()
        ann = coin.SoAnnotation()
        pick = coin.SoPickStyle()
        pick.style = coin.SoPickStyle.UNPICKABLE
        lit = coin.SoLightModel()
        lit.model = coin.SoLightModel.BASE_COLOR
        col = coin.SoBaseColor()
        col.rgb = (0.10, 0.62, 0.30)
        style = coin.SoDrawStyle()
        style.lineWidth = 3
        self.rco = coin.SoCoordinate3()
        self.rls = coin.SoLineSet()
        self.rmv = coin.SoTranslation()
        font = coin.SoFont()
        font.name = "Sans:Bold"
        font.size = 16
        self.rtx = coin.SoText2()
        self.rtx.justification = coin.SoText2.CENTER
        for n in (pick, lit, col, style, self.rco, self.rls, self.rmv, font, self.rtx):
            ann.addChild(n)
        self.rsw.addChild(ann)
        self.rsw.whichChild = -1
        vobj.RootNode.addChild(self.rsw)
        self.draw_block(vobj.Object)
        self.draw_grid(vobj.Object)

    def draw_block(self, obj):
        if not hasattr(self, "sw"):
            return
        from pivy import coin
        pts = list(getattr(obj, "Block", None) or [])
        while self.sep.getNumChildren() > 2:
            self.sep.removeChild(2)
        for a, b in zip(pts[0::2], pts[1::2]):
            p = (a + b) / 2                 # the object's own placement already applies to this node
            one, move, cube = coin.SoSeparator(), coin.SoTranslation(), coin.SoCube()
            move.translation = (p.x, p.y, p.z)
            cube.width, cube.height, cube.depth = b.x - a.x, b.y - a.y, b.z - a.z
            one.addChild(move)
            one.addChild(cube)
            self.sep.addChild(one)
        self.sw.whichChild = 0 if pts and obj.ViewObject.Visibility else -1

    def draw_grid(self, obj):
        if not hasattr(self, "rsw"):
            return
        n = getattr(obj, "GridMarks", None)
        if not n:
            self.rsw.whichChild = -1
            return
        x, y, z = n[0] * shapes.CELL / 2, n[1] * shapes.CELL / 2, shapes.GRID_Z + shapes.GRID_H
        off = n[2] if len(n) > 2 else 0
        pts = []
        for m in ((off, -off) if off else (0,)):
            for i in range(n[0] + 1):
                pts += [(m + i * shapes.CELL - x, -y, z), (m + i * shapes.CELL - x, y, z)]
            for j in range(n[1] + 1):
                pts += [(m - x, j * shapes.CELL - y, z), (m + x, j * shapes.CELL - y, z)]
        self.rco.point.setNum(0)
        self.rco.point.setValues(0, len(pts), pts)
        self.rls.numVertices.setNum(0)
        self.rls.numVertices.setValues(0, len(pts) // 2, [2] * (len(pts) // 2))
        self.rmv.translation = (0, -y - 12, z)
        self.rtx.string.setValue(T("2 times %d x %d cells" if off else "%d x %d cells", n[0], n[1]))
        self.rsw.whichChild = 0 if obj.ViewObject.Visibility else -1

    def onChanged(self, vobj, prop):
        if prop == "Visibility":
            self.draw_block(vobj.Object)
            self.draw_grid(vobj.Object)

    def updateData(self, obj, prop):
        if prop == "Shape":
            self.paint(obj)
        elif prop == "Block":
            self.draw_block(obj)
        elif prop == "GridMarks":
            self.draw_grid(obj)

    def paint(self, obj):
        faces = getattr(obj, "FaceColours", [])
        if faces and sum(faces[0::2]) == len(obj.Shape.Faces):
            cols = []
            for count, orange in zip(faces[0::2], faces[1::2]):
                cols += [shapes.ORANGE if orange else shapes.LIGHT] * count
            obj.ViewObject.DiffuseColor = cols

    def claimChildren(self):
        from . import objects as O
        obj = getattr(self, "Object", None)
        if obj is not None and O.role(obj) == "Level":
            return [x for x in getattr(obj, "ObjectLinks", []) if x is not None]
        if obj is None or O.role(obj) != "Rack":
            return []
        return [x for x in getattr(obj, "TreeItems", []) if x is not None]

    def getIcon(self):
        from . import objects as O
        kind = O.role(self.Object) if hasattr(self, "Object") else ""
        return icon({"Level": "AddLevel", "LoosePart": "LoosePart", "PrintSet": "Print", "TestSet": "TestSet"}.get(kind, "Rack"))

    def doubleClicked(self, vobj):
        from . import commands
        commands.edit(vobj.Object)
        return True

    def onDelete(self, vobj, sub):
        from . import objects as O
        obj = vobj.Object
        if O.role(obj) == "Level":
            O.drop_links(obj)
            O.close_gap(obj)
        elif O.role(obj) == "Rack":         # a rack without its base can't exist
            for child in O.dependents(obj):
                if O.role(child) == "Level":
                    O.drop_links(child)
                    child.StandsOn = None   # so deleting it doesn't restack the rest
                child.Document.removeObject(child.Name)
        return True

    def dumps(self):
        return None

    def loads(self, state):
        return None
