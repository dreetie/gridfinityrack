# -*- coding: utf-8 -*-
"""The buttons."""
import FreeCAD as App
import FreeCADGui as Gui
from . import icon, objects as O, plate
from .i18n import T


def _selected():
    return Gui.Selection.getSelection() if App.ActiveDocument else []


def _busy():
    return bool(Gui.Control.activeDialog())


def current_rack():
    """The rack of the selection, else the first one in the document."""
    for o in _selected():
        rack = O.rack_of(o)
        if rack is not None:
            return rack
    return next(iter(O.of_doc(App.ActiveDocument, "Rack")), None) if App.ActiveDocument else None


def chosen(kind):
    return next((o for o in _selected() if O.role(o) == kind), None)


def document(name):
    """The open document, or a new one."""
    if App.ActiveDocument is None:
        App.newDocument(name)
        Gui.ActiveDocument.ActiveView.viewIsometric()
    return App.ActiveDocument


def edit(obj):
    """Open the form that belongs to an object."""
    from . import forms as F
    if _busy():
        return
    r = O.role(obj)
    if r in ("PrintSet", "TestSet"):
        form = F.PrintForm(obj.Document, O.rack_of(obj), "test" if r == "TestSet" else "rack")
    elif r == "LoosePart":
        form = F.LooseForm(obj.Document, obj=obj)
    else:
        form = F.RackForm(obj.Document, "edit", obj=obj)
    Gui.Control.showDialog(form)


class _Command:
    icon = menu = tip = ""

    def GetResources(self):
        return {"Pixmap": icon(self.icon), "MenuText": T(self.menu), "ToolTip": T(self.tip)}

    def IsActive(self):
        return not _busy() and current_rack() is not None


# ------------------------------------------------------------------ the buttons
class NewRack(_Command):
    icon, menu, tip = "NewRack", "Make rack", "Make a rack with a first level, on your baseplate if you have one"

    def IsActive(self):
        return not _busy()

    def Activated(self):
        from . import forms as F
        doc = document(T("Rack"))
        plates = [o for o in _selected() if plate.read(o) is not None] or plate.plates(doc)
        objs = O.pick([o for o in _selected() if o not in plates])

        def make():
            rack = O.make_rack(doc, baseplate=plates[0] if plates else None)
            O.make_level(rack, objs=objs)
            doc.recompute()
            return rack
        Gui.Control.showDialog(F.RackForm(doc, "rack", make=make))


class AddLevel(_Command):
    icon, menu, tip = "AddLevel", "Add level", "Put a level on top"

    def Activated(self):
        from . import forms as F
        rack = current_rack()
        used = [x for level in O.levels_of(rack) for x in level.OwnObjects]
        objs = [o for o in O.pick(_selected()) if o not in used]

        def make():
            level = O.make_level(rack, objs=objs)
            rack.Document.recompute()
            return level
        Gui.Control.showDialog(F.RackForm(rack.Document, "level", make=make))


class LoosePart(_Command):
    icon, menu = "LoosePart", "Loose part"
    tip = "Make one part on its own, such as posts or stops. Click a level first to copy its sizes"

    def IsActive(self):
        return not _busy()

    def Activated(self):
        from . import forms as F
        doc = document(T("Loose parts"))
        source = chosen("Level") or current_rack()

        def make():
            part = O.make_loose(doc, source)
            doc.recompute()
            return part
        Gui.Control.showDialog(F.LooseForm(doc, make=make))


class Edit(_Command):
    icon, menu, tip = "Edit", "Edit", "Change your rack, a level or a loose part. Double-clicking works too"

    def target(self):
        mine = [o for o in _selected() if O.role(o)] + [o.RackLevel for o in _selected() if O.is_ours(o) and o.RackLevel]
        theirs = O.pick(_selected())
        mine += [v for v in O.of_doc(App.ActiveDocument, "Level") if any(o in v.OwnObjects for o in theirs)]
        return mine[0] if mine else current_rack() or next(iter(O.of_doc(App.ActiveDocument, "LoosePart")), None)

    def IsActive(self):
        return not _busy() and App.ActiveDocument is not None and self.target() is not None

    def Activated(self):
        edit(self.target())


class Print(_Command):
    icon, menu, tip = "Print", "Print", "See what to print and save it for your slicer"

    def IsActive(self):
        return not _busy() and App.ActiveDocument is not None \
            and (current_rack() is not None or bool(O.of_doc(App.ActiveDocument, "LoosePart")))

    def Activated(self):
        from . import forms as F
        rack = current_rack()
        levels = [o.RackLevel if O.is_ours(o) else o for o in _selected()]
        levels = [o for o in levels if O.role(o) == "Level" and O.rack_of(o) == rack]
        Gui.Control.showDialog(F.PrintForm(App.ActiveDocument, rack, "loose" if rack is None or chosen("LoosePart") else "rack",
                                           levels))


class LargestGrid(_Command):
    icon, menu, tip = "Grid", "Largest grid", "Show or hide how many Gridfinity cells fit in every level"

    def Activated(self):
        rack = current_rack()
        rack.Document.openTransaction(T(self.menu))
        rack.ShowLargestGrid = not rack.ShowLargestGrid
        rack.Document.recompute()
        rack.Document.commitTransaction()


class FreeSpace(_Command):
    icon, menu, tip = "Space", "Free space", "Show or hide the grey block that stands for the room in every level"

    def GetResources(self):
        return dict(super().GetResources(), CmdType="ForEdit")          # so the button also works while a form is open

    def IsActive(self):
        return current_rack() is not None

    def Activated(self):
        rack, alone = current_rack(), not _busy()           # an open form has its own undo step
        if alone:
            rack.Document.openTransaction(T(self.menu))
        rack.ShowFreeSpace = not rack.ShowFreeSpace
        rack.Document.recompute()
        if alone:
            rack.Document.commitTransaction()


# ------------------------------------------------------------------ only in the menu and under the right mouse button
class _Move(_Command):
    step = 0

    def IsActive(self):
        level = chosen("Level")
        if _busy() or level is None or O.rack_of(level) is None:
            return False
        return 0 < level.LevelNumber + self.step <= len(O.levels_of(O.rack_of(level)))

    def Activated(self):
        level = chosen("Level")
        doc = level.Document
        doc.openTransaction(T(self.menu))
        O.move_level(level, self.step)
        doc.recompute()
        doc.commitTransaction()


class Up(_Move):
    icon, menu, tip, step = "Up", "Level up", "Swap the chosen level with the one above it", 1


class Down(_Move):
    icon, menu, tip, step = "Down", "Level down", "Swap the chosen level with the one below it", -1


class Delete(_Command):
    icon, menu = "Delete", "Delete from rack"
    tip = "Remove what you selected; the levels above it move down. Your own objects stay"

    def IsActive(self):
        return not _busy() and any(O.role(o) for o in _selected())

    def Activated(self):
        doc = App.ActiveDocument
        names = [o.Name for o in _selected() if O.role(o)]
        Gui.Selection.clearSelection()
        doc.openTransaction(T(self.menu))
        for n in names:
            o = doc.getObject(n)
            if o is not None:
                O.delete(o)
        doc.recompute()
        doc.commitTransaction()


BUTTONS = [("GridfinityRack_New", NewRack), ("GridfinityRack_AddLevel", AddLevel), ("GridfinityRack_LoosePart", LoosePart),
           ("GridfinityRack_Edit", Edit), ("GridfinityRack_Print", Print), ("GridfinityRack_LargestGrid", LargestGrid),
           ("GridfinityRack_FreeSpace", FreeSpace)]
MORE = [("GridfinityRack_Up", Up), ("GridfinityRack_Down", Down), ("GridfinityRack_Delete", Delete)]


def names(group):
    return [n for n, _ in group]


def register():
    for name, cls in BUTTONS + MORE:
        Gui.addCommand(name, cls())
