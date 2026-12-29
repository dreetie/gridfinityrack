# -*- coding: utf-8 -*-
"""The forms. Each change shows in the model at once; Cancel takes everything back."""
import math
import os
import time
import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore, QtGui, QtWidgets
from . import icon, objects as O, output, plate, shapes, stops
from .i18n import SETTINGS, T, dutch
from .plate_map import PlateMap


# ------------------------------------------------------------------ small widgets
class Counter(QtWidgets.QSpinBox):
    """Number of cells or units. The arrows only pass values that can be built; a typed one is corrected afterwards.
    name: what shapes.correct calls this number."""

    def __init__(self, value, allowed, name):
        super().__init__()
        self.allowed, self.name = list(allowed), name
        self.setRange(1, 99)
        self.setValue(value)

    def stepBy(self, n):
        up = [v for v in self.allowed if v > self.value()]
        down = [v for v in self.allowed if v < self.value()]
        if n > 0 and up:
            self.setValue(up[min(n, len(up)) - 1])
        elif n < 0 and down:
            self.setValue(down[max(n, -len(down))])

    def good(self):
        return self.value() in self.allowed


def mm_field(value, lo, hi, step=1.0, decimals=1, suffix=" mm"):
    w = QtWidgets.QDoubleSpinBox()
    w.setDecimals(decimals)
    w.setRange(lo, hi)
    w.setSingleStep(step)
    w.setSuffix(suffix)
    w.setValue(value)
    return w


def quietly(widget, value):
    """Change a field without starting a new round."""
    old = widget.blockSignals(True)
    if isinstance(widget, QtWidgets.QAbstractButton):
        widget.setChecked(value)
    elif isinstance(widget, QtWidgets.QComboBox):
        widget.setCurrentIndex(max(0, widget.findData(value)))
    else:
        widget.setValue(value)
    widget.blockSignals(old)


def choice(values, value):
    """Drop-down list that shows translated texts and keeps the English value as its data."""
    w = QtWidgets.QComboBox()
    for v in values:
        w.addItem(T(v), v)
    w.setCurrentIndex(max(0, w.findData(value)))
    return w


def with_info(widget):
    """(row, label): a field with its real size beside it."""
    row, label = QtWidgets.QHBoxLayout(), QtWidgets.QLabel()
    widget.setMinimumWidth(64)
    row.addWidget(widget)
    row.addWidget(label, 1)
    return row, label


def text(value="", grey=False):
    label = QtWidgets.QLabel(value)
    label.setWordWrap(True)
    if grey:
        label.setStyleSheet("color: #7b8085;")
    return label


class Drawer(QtWidgets.QWidget):
    """A closed drawer for what most people never need."""

    def __init__(self, title):
        super().__init__()
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(0, 6, 0, 0)
        self.handle = QtWidgets.QToolButton()
        self.handle.setText(title)
        self.handle.setCheckable(True)
        self.handle.setAutoRaise(True)
        self.handle.setArrowType(QtCore.Qt.RightArrow)
        self.handle.setToolButtonStyle(QtCore.Qt.ToolButtonTextBesideIcon)
        self.body = QtWidgets.QWidget()
        self.rows = QtWidgets.QFormLayout(self.body)
        self.rows.setContentsMargins(18, 0, 0, 0)
        self.body.setVisible(False)
        lay.addWidget(self.handle)
        lay.addWidget(self.body)
        self.handle.toggled.connect(self.open)

    def open(self, on):
        self.handle.setArrowType(QtCore.Qt.DownArrow if on else QtCore.Qt.RightArrow)
        self.body.setVisible(on)


def save_parts(doc, keys, name):
    """Ask for a place and save the parts there. Returns a line about how it went, or "" if the user cancelled."""
    p = App.ParamGet(SETTINGS)
    folder = os.path.dirname(doc.FileName) if doc.FileName else p.GetString("Folder", os.path.expanduser("~"))
    path, kind = QtWidgets.QFileDialog.getSaveFileName(Gui.getMainWindow(), T("Save print file"),
                                                       os.path.join(folder, name + ".3mf"), "3MF (*.3mf);;STL (*.stl)")
    if not path:
        return ""
    if not path.lower().endswith((".3mf", ".stl")):
        path += ".stl" if "stl" in kind else ".3mf"
    try:
        output.export(keys, path)
    except Exception as e:
        return T("Saving failed: %s", e)
    p.SetString("Folder", os.path.dirname(path))
    done = T("Saved as %s. Open it in your slicer and let it arrange the parts.", os.path.basename(path))
    return done + T(" Your own print profile counts for everything; there are no settings in the file.")


def save_button(action):
    b = QtWidgets.QPushButton(T("Save print file..."))
    b.setIcon(QtGui.QIcon(icon("Export")))
    b.clicked.connect(action)
    return b


class Clicks:
    """The fields that make the clicks tighter or looser. only: names of the properties to show, None for all."""

    def __init__(self, obj, rows, changed, only=None, stop_type=True):
        self.type = choice(stops.TYPES, obj.StopType)
        self.type_label, self.fields, self.labels = QtWidgets.QLabel(T("Stops")), {}, {}
        rows.addRow(self.type_label, self.type)
        self.type.currentIndexChanged.connect(changed)
        for prop, _, label, val, lo, hi, step, hint in shapes.FITS:
            w = mm_field(getattr(obj, prop), lo, hi, step, 2)
            w.setKeyboardTracking(False)
            w.setToolTip((T(hint) + ". " if hint else "") + T("Default %g mm", val))
            self.fields[prop], self.labels[prop] = w, QtWidgets.QLabel(T(label))
            rows.addRow(self.labels[prop], w)
            w.valueChanged.connect(changed)
        self.back = QtWidgets.QPushButton(T("Everything back to default"))
        self.back.clicked.connect(self.reset)
        rows.addRow(self.back)
        self.show_only(only, stop_type)

    def show_only(self, only, stop_type=True):
        for prop, w in self.fields.items():
            for x in (w, self.labels[prop]):
                x.setVisible(only is None or prop in only)
        for x in (self.type, self.type_label):
            x.setVisible(stop_type)

    def values(self):
        return dict({p: round(w.value(), 3) for p, w in self.fields.items()}, StopType=self.type.currentData())

    def reset(self):
        self.type.setCurrentIndex(self.type.findData(stops.DEFAULT))
        for prop, _, _, val, *_ in shapes.FITS:
            self.fields[prop].setValue(val)


def bring_into_view(doc_name, names):
    """Fit these objects in the part of the 3D view that no panel covers. The direction of the view stays."""
    try:
        doc = App.getDocument(doc_name)
        objs = [o for o in map(doc.getObject, names) if o is not None]
        bb = None
        for o in objs:
            b = O.around(o) if O.role(o) == "Rack" else O._bounds(o)
            if b is not None:
                bb = App.BoundBox(b) if bb is None else bb.united(b)
        if bb is None:
            return
        view = Gui.getDocument(doc_name).activeView()
        cam, scene = view.getCameraNode(), view.graphicsView()
        area = scene.viewport()                         # scene stays in a variable: Qt drops the viewport without it
    except Exception:                                   # the document or its 3D view is gone
        return
    wide, high = max(50, area.width()), max(50, area.height())
    left, right, x0 = 0, wide, area.mapToGlobal(QtCore.QPoint(0, 0)).x()
    main = Gui.getMainWindow()
    for w in main.findChildren(QtWidgets.QTabWidget) + main.findChildren(QtWidgets.QDockWidget):
        if w.isVisible() and (w.objectName().startswith("Overlay") or isinstance(w, QtWidgets.QDockWidget)):
            a = w.mapToGlobal(QtCore.QPoint(0, 0)).x() - x0
            b = a + w.width()
            if b <= 0 or a >= wide or w.width() > 0.7 * wide or w.height() < 0.2 * high:
                continue
            if a + b < wide:
                left = max(left, b)
            else:
                right = min(right, a)
    if right - left < 0.25 * wide:
        left, right = 0, wide
    turn = App.Rotation(*cam.orientation.getValue().getValue())
    ex, ey, ez = (turn.multVec(App.Vector(*v)) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    points = [bb.getPoint(i) - bb.Center for i in range(8)]
    sx, sy, sz = (2 * max(abs(p.dot(e)) for p in points) for e in (ex, ey, ez))
    scale = max(sx / (0.86 * (right - left)), sy / (0.86 * high))           # mm per pixel
    small = min(wide, high)                                                 # the camera's height counts for this side
    if hasattr(cam, "heightAngle"):
        slope = 2 * math.tan(cam.heightAngle.getValue() / 2)
        away = scale * small / slope + sz / 2
        scale = away * slope / small
    else:
        cam.height.setValue(scale * small)
        away = sx + sy + sz
    at = bb.Center + ex * ((wide - left - right) / 2 * scale) + ez * away
    cam.position.setValue(at.x, at.y, at.z)
    cam.focalDistance.setValue(away)
    cam.nearDistance.setValue(max(1.0, away - sz))
    cam.farDistance.setValue(away + sz)
    view.redraw()


# ------------------------------------------------------------------ forms
class Form:
    """Base of all forms: runs inside one undo step."""
    title, icon = "", "Rack"

    def __init__(self, doc, make=None, obj=None):
        self.doc = doc
        doc.openTransaction(T(self.title))
        self.obj = make() if make else obj
        self.new = make is not None
        self.note, self.noted = "", 0.0
        self.counters = []
        self.form = QtWidgets.QWidget()
        self.form.setWindowTitle(T(self.title))
        self.form.setWindowIcon(QtGui.QIcon(icon(self.icon)))
        self.lay = QtWidgets.QVBoxLayout(self.form)
        self.timer = self._timer(150, self.refresh)
        # a number that can't be built is corrected once the typing has stopped
        self.rest = self._timer(1800, self.check_all)
        self.message = text()
        self.message.setStyleSheet("color: #d9822b;")
        self.build()
        self.lay.addStretch()
        self.refresh()
        if self.new:
            self.zoom()

    def _timer(self, ms, action):
        t = QtCore.QTimer(self.form)
        t.setSingleShot(True)
        t.setInterval(ms)
        t.timeout.connect(action)
        return t

    def zoom(self):
        try:
            Gui.SendMsgToActiveView("ViewFit")
        except Exception:
            pass

    def look(self, wait=60):
        """Bring the rack and the parts beside it into view, once the form itself has its place on the screen."""
        doc, names = self.doc.Name, [o.Name for o in self.sights()]
        QtCore.QTimer.singleShot(wait, lambda: bring_into_view(doc, names))

    def sights(self):
        return []

    def build(self):
        pass

    def store(self):
        """Copy the fields into the objects."""

    def show(self):
        """Update the texts after a recompute."""

    def counter(self, value, name):
        allowed = {"width": shapes.widths(), "depth": shapes.depths(), "height": shapes.heights(),
                   "beam": range(shapes.CELLS_X[0], shapes.MAX_BAY + 1)}[name]
        w = Counter(value, allowed, name)
        w.valueChanged.connect(self.changed)
        w.editingFinished.connect(lambda: self.check(w))
        self.counters.append(w)
        return w

    def check(self, w):
        v, why = shapes.correct(w.name, w.value())
        if why:
            quietly(w, v)
            self.note, self.noted = why, time.time()
            self.refresh()

    def check_all(self):
        for w in self.counters:
            self.check(w)

    def changed(self, *_):
        if not all(w.good() for w in self.counters):
            self.rest.start()
        if time.time() - self.noted > 0.5:
            self.note = ""
        self.timer.start()

    def refresh(self, *_):
        self.timer.stop()
        self.store()
        self.doc.recompute()
        self.show()
        self.message.setText(self.note)
        self.message.setVisible(bool(self.note))

    def getStandardButtons(self):
        b = QtWidgets.QDialogButtonBox
        v = b.Ok | b.Cancel
        return v if not hasattr(v, "value") else v.value

    def isAllowedAlterDocument(self):
        return False

    def isAllowedAlterSelection(self):
        return True

    def isAllowedAlterView(self):
        return True

    def accept(self):
        self.rest.stop()
        self.check_all()
        self.refresh()
        if time.time() - self.noted < 0.7:        # a number was corrected by this very click: let it be read first
            self.noted = 0.0
            return False
        self.finish()
        self.doc.commitTransaction()
        Gui.Control.closeDialog()
        return True

    def finish(self):
        """Anything to do before the changes are kept."""

    def reject(self):
        self.rest.stop()
        self.timer.stop()
        self.doc.abortTransaction()
        self.doc.recompute()
        Gui.Control.closeDialog()
        return True


class RackForm(Form):
    """One form for the rack and its levels. what: "rack" (new rack), "level" (new level) or "edit"."""

    def __init__(self, doc, what, make=None, obj=None):
        self.what = what
        self.title = {"rack": "Make rack", "level": "Add level", "edit": "Edit"}[what]
        self.icon = {"rack": "NewRack", "level": "AddLevel", "edit": "Edit"}[what]
        super().__init__(doc, make, obj)

    # -------------------------------------------------------------- building the form
    def build(self):
        self.rack = O.rack_of(self.obj)
        self.rack.touch()                   # the plate may have been moved along with a Part around it
        levels = O.levels_of(self.rack)
        for v in levels:                    # racks of an older version get their links here
            O.sync_links(v, O.pick(v.OwnObjects))
        self.level = self.obj if O.role(self.obj) == "Level" else (levels[0] if levels else None)
        self.more = Drawer(T("More options"))
        self.whole = self.what != "level"
        if self.whole:
            self.build_rack()
        if self.level is not None:
            self.build_level(levels)
        if self.whole and self.level is not None:
            self.top = QtWidgets.QCheckBox(T("Grid on top"))
            self.top.setToolTip(T("A Gridfinity grid over the whole top of the rack, on 4 extra posts"))
            self.top.setChecked(self.rack.TopGrid)
            self.top_info = text(grey=True)
            self.lay.addWidget(self.top)
            self.lay.addWidget(self.top_info)
            self.top.toggled.connect(self.top_changed)
        self.info = text()
        for w in (self.info, self.message, self.more):
            self.lay.addWidget(w)
        self.build_more()
        if self.new and self.level is not None and O.own_objects(self.level):
            self.suggest()

    def build_rack(self):
        rack = self.rack
        rows = QtWidgets.QFormLayout()
        self.lay.addLayout(rows)
        self.nx, self.ny = self.counter(rack.CellsWide, "width"), self.counter(rack.CellsDeep, "depth")
        row, self.nx_info = with_info(self.nx)
        rows.addRow(T("Cells wide"), row)
        row, self.ny_info = with_info(self.ny)
        rows.addRow(T("Cells deep"), row)
        self.map = PlateMap()
        self.map.moved.connect(self.move)
        self.hint = text(grey=True)
        self.turn_button = QtWidgets.QPushButton(T("Turn a quarter"))
        self.turn_button.clicked.connect(self.turn)
        self.place = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(self.place)
        lay.setContentsMargins(0, 4, 0, 4)
        lay.addWidget(self.hint)
        lay.addWidget(self.map)
        line = QtWidgets.QHBoxLayout()
        line.addWidget(self.turn_button)
        line.addStretch()
        lay.addLayout(line)
        self.lay.addWidget(self.place)

    def build_level(self, levels):
        rows = QtWidgets.QFormLayout()
        self.lay.addLayout(rows)
        self.pick = QtWidgets.QComboBox()
        if self.what == "edit" and len(levels) > 1:
            self.pick.addItems([v.Label for v in levels])
            self.pick.setCurrentIndex(levels.index(self.level))
            self.pick.currentIndexChanged.connect(lambda i: self.other_level(O.levels_of(self.rack)[i]))
            rows.addRow(T("Which level"), self.pick)
        self.u = self.counter(self.level.HeightU, "height")
        row, self.u_info = with_info(self.u)
        rows.addRow(T("Height in U"), row)
        self.anything = QtWidgets.QRadioButton(T("Loose things, as large as fits"))
        self.exact = QtWidgets.QRadioButton(T("One object, made to measure"))
        self.bins = QtWidgets.QRadioButton(T("Gridfinity bins (on a grid plate)"))
        self.bins.setToolTip(T("New: not tested as a print yet"))
        self.size = QtWidgets.QWidget()
        box = QtWidgets.QVBoxLayout(self.size)
        box.setContentsMargins(22, 0, 0, 4)
        line = QtWidgets.QHBoxLayout()
        self.w, self.d, self.h = (mm_field(1, 1, 1000, suffix="") for _ in range(3))
        for w, tip in ((self.w, "Width"), (self.d, "Depth"), (self.h, "Height")):
            w.setToolTip(T(tip))
            w.setMinimumWidth(62)
            line.addWidget(w)
            line.addWidget(QtWidgets.QLabel("mm" if w is self.h else "x"))
        line.addStretch()
        self.which = QtWidgets.QComboBox()
        self.which.setToolTip(T("Choose it from the list, or click it in the 3D view and then on the button"))
        box.addWidget(self.which)
        box.addLayout(line)
        self.own = QtWidgets.QPushButton(T("Use the object that I clicked"))
        self.own.clicked.connect(self.take)
        box.addWidget(self.own)
        self.copy = text(T("A copy of your object stands on the level and follows it. The original stays where you made it, "
                           "hidden."), True)
        box.addWidget(self.copy)
        self.clicked = O.pick(Gui.Selection.getSelection(self.doc.Name))      # what was selected before the form opened
        self.last = []
        col = QtWidgets.QVBoxLayout()
        for w in (self.anything, self.exact, self.size, self.bins):
            col.addWidget(w)
        rows.addRow(T("What goes on it?"), col)
        self.handles = QtWidgets.QCheckBox(T("With handles"))
        rows.addRow("", self.handles)
        self.load()
        for w in (self.bins, self.handles):
            w.toggled.connect(self.changed)
        self.exact.toggled.connect(self.exact_changed)
        self.which.currentIndexChanged.connect(self.choose)
        for w in (self.w, self.d, self.h):
            w.valueChanged.connect(self.changed)

    def build_more(self):
        rows = self.more.rows
        self.on = QtWidgets.QComboBox()
        plates, now = plate.plates(self.doc), self.rack.Baseplate
        if self.whole and (plates or now):
            for p in plates + ([now] if now and now not in plates else []):
                self.on.addItem(p.Label, p.Name)
            self.on.addItem(T("Loose, without a baseplate"), "")
            self.on.setCurrentIndex(max(0, self.on.findData(now.Name if now else "")))
            self.on.currentIndexChanged.connect(self.changed)
            rows.addRow(T("Stands on"), self.on)
        if self.level is None:
            self.more.setVisible(self.on.count() > 0)
            return
        rows.addRow(text(T("These parts belong to it:")))
        grid = QtWidgets.QGridLayout()
        self.pieces = {}
        titles = {"EndPieces": "End pieces", "SideBeams": "Side beams", "Slats": "Slats", "Stops": "Stops", "Posts": "Posts",
                  "Feet": "Feet"}
        for i, n in enumerate([n for n in O.PIECES if n != "Handles"] + (["Feet"] if self.whole else [])):
            self.pieces[n] = QtWidgets.QCheckBox(T(titles[n]))
            grid.addWidget(self.pieces[n], i // 2, i % 2)
        rows.addRow(grid)
        self.load_pieces()
        for c in self.pieces.values():
            c.toggled.connect(self.changed)

    def load(self):
        level = self.level
        self.objs = O.own_objects(level)
        quietly(self.u, level.HeightU)
        grid, exact = O.is_grid(level), bool(self.objs or level.ExactSize)
        for w, v in ((self.anything, not grid and not exact), (self.exact, not grid and exact), (self.bins, grid),
                     (self.handles, level.Handles)):
            quietly(w, v)
        self.last = []
        self.load_size()

    def load_size(self):
        level = self.level
        old = self.which.blockSignals(True)
        self.which.clear()
        self.things = [[]] + [[o] for o in O.candidates(self.doc)]
        if self.objs and self.objs not in self.things:
            self.things.append(self.objs)
        for t in self.things:
            self.which.addItem(" + ".join(o.Label for o in t) if t else T("Type its size"))
        self.which.setCurrentIndex(self.things.index(self.objs))
        self.which.blockSignals(old)
        size = O.stand(self.objs, O.settings(self.rack))[0] if self.objs else (
            level.ObjectWidth.Value, level.ObjectDepth.Value, level.ObjectHeight.Value)
        for w, v in zip((self.w, self.d, self.h), size):
            quietly(w, v)

    def load_pieces(self):
        for n, c in self.pieces.items():
            quietly(c, getattr(self.rack if n == "Feet" else self.level, n))

    # -------------------------------------------------------------- actions
    def top_changed(self, on):
        """The grid on top hangs 1U into the highest level, so that level grows or shrinks along with it."""
        level = O.levels_of(self.rack)[-1]
        u = max(shapes.MIN_U, min(shapes.MAX_U, level.HeightU + (shapes.TOP_U if on else -shapes.TOP_U)))
        level.HeightU = u
        if level == self.level:
            quietly(self.u, u)
        self.changed()

    def show_top(self):
        """How high the grid on top lies, and how to bring it level with the one of another rack."""
        rack = self.rack
        self.top.setEnabled(rack.CellsWide <= shapes.MAX_BAY)
        if not self.top.isEnabled():
            self.top_info.setText(T("The grid on top goes on racks up to 6 cells wide."))
            return
        total = O.top_grid_units(rack)
        self.top_info.setVisible(total is not None)
        if total is None:
            return
        lines = [T("The grid lies at %dU (%d mm above your baseplate). Racks with the same number of U form one grid.",
                   total, total * shapes.UNIT)]
        for other in O.of_doc(self.doc, "Rack"):
            u = O.top_grid_units(other) if other != rack else None
            if u is not None:
                diff = u - total
                lines.append(T("%s: %dU, the same height.", other.Label, u) if not diff else
                             T("%s: %dU. Make a level here %dU higher to match it." if diff > 0 else
                               "%s: %dU. Make a level here %dU lower to match it.", other.Label, u, abs(diff)))
        lines.append(T("It holds up to 2 kg spread out, or 1 kg in the middle. Don't lift the rack by this grid."))
        self.top_info.setText("\n".join(lines))

    def other_level(self, level):
        """Go on with another level; the one that was open is stored first."""
        self.refresh()
        self.level = level
        self.note = ""
        self.load()
        self.load_pieces()
        self.refresh()

    def move(self, x, y):
        self.rack.StartX, self.rack.StartY = x, y
        self.changed()

    def turn(self):
        rack = self.rack
        O.turn(rack)
        p = plate.read(rack.Baseplate)
        if p is not None:
            rack.StartX, rack.StartY = plate.inside(p, (rack.StartX, rack.StartY), *O.cells_on_plate(rack))
        self.refresh()

    def exact_changed(self, on):
        """Someone who chooses "one object" with an object selected means that object."""
        objs = (self.last or O.pick(Gui.Selection.getSelection(self.doc.Name)) or self.clicked) if on and not self.objs else []
        if objs:
            self.use(objs)
        else:
            self.changed()

    def take(self):
        """Use the object that is selected in the 3D view."""
        objs = O.pick(Gui.Selection.getSelection(self.doc.Name))
        if objs:
            self.use(objs)
            return
        self.note, self.noted = T("First click your object in the 3D view, and then this button."), 0.0
        self.message.setText(self.note)
        self.message.setVisible(True)

    def choose(self, i):
        """Another line of the list: an object, or the first one to type the size."""
        self.use(self.things[i])

    def use(self, objs):
        self.objs = self.last = objs
        self.note = ""
        quietly(self.exact, True)
        O.put(self.level, "Filling", O.FILLINGS[0])
        O.sync_links(self.level, objs)
        if objs:
            self.suggest()
            self.load_size()
        self.refresh()

    def suggest(self):
        """Give the rack the cells and height that the chosen objects need."""
        S = O.settings(self.rack)
        w, d, h = O.stand(O.own_objects(self.level), S)[0]
        quietly(self.u, min(shapes.MAX_U, shapes.units_for(h)))
        self.level.HeightU = self.u.value()
        if shapes.fits(w, d, S):
            return
        need = min(filter(None, (shapes.cells_for(w, d, S), shapes.cells_for(d, w, S))), key=lambda n: n[0] * n[1], default=None)
        if need:
            wide, deep = shapes.correct("width", max(need[0], S["cells_x"]))[0], max(need[1], S["cells_y"])
            self.rack.CellsWide, self.rack.CellsDeep = wide, deep
            if self.whole:
                quietly(self.nx, wide)
                quietly(self.ny, deep)
            self.note = T("Your object needs a rack of %d x %d cells. I changed that.", wide, deep)
        else:
            self.note = T("Your object of %d x %d mm is too large for a rack.", w, d)

    # -------------------------------------------------------------- fields -> model -> texts
    def store(self):
        rack, level = self.rack, self.level
        if self.whole:
            if self.nx.good():
                O.put(rack, "CellsWide", self.nx.value())
            if self.ny.good():
                O.put(rack, "CellsDeep", self.ny.value())
            if level is not None:
                O.put(rack, "TopGrid", self.top.isChecked())
            if self.on.count():
                name = self.on.currentData()
                O.put(rack, "Baseplate", self.doc.getObject(name) if name else None)
            p = plate.read(rack.Baseplate)
            if p is not None and p.usable:
                x, y = plate.inside(p, (rack.StartX, rack.StartY), *O.cells_on_plate(rack))
                O.put(rack, "StartX", x)
                O.put(rack, "StartY", y)
        if level is None:
            return
        for prop, w in (("ObjectWidth", self.w), ("ObjectDepth", self.d), ("ObjectHeight", self.h)):
            if abs(getattr(level, prop).Value - w.value()) > 1e-6:
                setattr(level, prop, w.value())
        if not self.exact.isChecked():
            self.objs = []
        O.put(level, "ExactSize", self.exact.isChecked())
        O.put(level, "Filling", O.FILLINGS[1 if self.bins.isChecked() else 0])
        O.put(level, "Handles", self.handles.isChecked())
        for n, c in self.pieces.items():
            O.put(rack if n == "Feet" else level, n, c.isChecked())
        O.sync_links(level, self.objs)
        if self.u.good():
            O.put(level, "HeightU", self.u.value())

    def show(self):
        rack, level = self.rack, self.level
        if self.whole:
            for label, n in ((self.nx_info, rack.CellsWide), (self.ny_info, rack.CellsDeep)):
                label.setText("= %d mm" % (n * shapes.CELL))
            p = plate.read(rack.Baseplate)
            on = p is not None and p.usable
            self.place.setVisible(on)
            if on:
                others = [o for o in O.of_doc(self.doc, "Rack") if o != rack and o.Baseplate == rack.Baseplate]
                size = O.cells_on_plate(rack)
                self.map.set_map((p.nx, p.ny), plate.inside(p, (rack.StartX, rack.StartY), *size), size,
                                 O.taken_cells(others), p.gaps)
                self.hint.setText(T("Your baseplate is deeper than it is wide. Turn the rack if that suits you better.")
                                  if p.ny > p.nx and not rack.Turned and rack.CellsWide > rack.CellsDeep
                                  else T("Drag the rack to its place on your baseplate."))
        out = []
        if level is not None:
            pl = O.plan(level)
            if pl["u"] != self.u.value() and self.u.good() and pl["u"] <= shapes.MAX_U:
                self.note = T("Your object needs %dU, so that is how high I make the level." if pl["exact"] else
                              "Under the grid on top a level is at least %dU high.", pl["u"])
                quietly(self.u, pl["u"])
                O.put(level, "HeightU", pl["u"])
            self.u_info.setText("= %d mm" % shapes.level_height(pl["u"]))
            out += [t for t in level.Info if t]
            w, d = pl["size"][:2]
            if pl["exact"] and not shapes.fits(w, d, pl["S"]):
                need = shapes.cells_for(w, d, pl["S"])
                out.append(T("A rack of %d x %d cells is large enough", *need) if need else T("It is too large for any rack"))
            if pl["grid"]:
                out.append(T("The grid plate is new and not tested as a print yet"))
            self.size.setVisible(self.exact.isChecked())
            for w in (self.w, self.d, self.h):
                w.setEnabled(not self.objs)
            self.copy.setVisible(bool(self.objs))
            if self.objs and self.exact.isChecked():
                for w, v in zip((self.w, self.d, self.h), pl["size"]):      # the other way round after a quarter turn
                    quietly(w, v)
            for n in ("Slats", "Stops"):
                self.pieces[n].setEnabled(not pl["grid"])
        if rack.CellsWide > shapes.MAX_BAY:
            out.append(T("At this width the rack gets a support in the middle. It is new and not tested as a print yet"))
            out.append(shapes.lift_text(rack.CellsWide))
        if self.whole:
            out += rack.Info
            if level is not None:
                self.show_top()
        self.info.setText("\n".join(t if t.endswith(".") else t + "." for t in out))


class LooseForm(Form):
    """One part on its own: which, its size, how many, and straight to a print file."""
    title, icon = "Loose part", "LoosePart"

    def sights(self):
        rack = O.rack_of(self.obj)
        return ([rack] if rack is not None else []) + [self.obj]

    def refresh(self, *_):
        super().refresh()
        if self.new:                                    # it lies on a free spot, also after it grew
            O.put_beside(self.obj)
            self.doc.recompute()
        self.look()

    def accept(self):
        done = super().accept()
        if done:
            self.look(300)
        return done

    def reject(self):
        rack = O.rack_of(self.obj)
        self.sights = lambda: [rack] if rack is not None else [] if self.new else [self.obj]
        doc, names = self.doc.Name, [o.Name for o in self.sights()]
        super().reject()
        QtCore.QTimer.singleShot(300, lambda: bring_into_view(doc, names))
        return True

    def zoom(self):
        self.look(300)

    def build(self):
        o = self.obj
        rows = QtWidgets.QFormLayout()
        self.lay.addLayout(rows)
        self.kind = choice(shapes.LOOSE, o.PartKind)
        rows.addRow(T("Part"), self.kind)
        self.fields = {}

        def field(prop, title, widget):
            label = QtWidgets.QLabel(T(title))
            row, note = with_info(widget)
            holder = QtWidgets.QWidget()
            row.setContentsMargins(0, 0, 0, 0)
            holder.setLayout(row)
            rows.addRow(label, holder)
            self.fields[prop] = (widget, label, holder, note)

        field("CellsWide", "Cells long", self.counter(o.CellsWide, "beam"))
        field("CellsDeep", "Cells deep", self.counter(o.CellsDeep, "depth"))
        field("HeightU", "Height in U", self.counter(o.HeightU, "height"))
        self.side = choice(shapes.SIDES, o.StopSide)
        field("StopSide", "Which side", self.side)
        self.n = QtWidgets.QSpinBox()
        self.n.setRange(1, 200)
        self.n.setValue(o.PieceCount)
        field("PieceCount", "How many", self.n)
        self.touched = not self.new                     # the number follows the part until someone changes it
        self.info = text(grey=True)
        self.lay.addWidget(self.info)
        self.along = QtWidgets.QCheckBox(T("Also in the print file of the whole rack"))
        self.along.setChecked(o.PrintWithRack)
        self.along.setVisible(O.rack_of(o) is not None)
        self.lay.addWidget(self.along)
        self.lay.addWidget(self.message)
        self.save = save_button(self.save_file)
        self.lay.addWidget(self.save)
        self.saved = text()
        self.lay.addWidget(self.saved)
        self.more = Drawer(T("More options: clicks tighter or looser"))
        self.lay.addWidget(self.more)
        self.clicks = Clicks(o, self.more.rows, self.changed)
        self.more.setVisible(O.rack_of(o) is None)      # with a rack its clicks are set in one place, under Print
        self.kind.currentIndexChanged.connect(self.other_kind)
        self.side.currentIndexChanged.connect(self.changed)
        self.along.toggled.connect(self.changed)
        self.n.valueChanged.connect(self.count_changed)

    def count_changed(self, *_):
        self.touched = True
        self.changed()

    def other_kind(self, *_):
        self.obj.PartKind = self.kind.currentData()
        if not self.touched:
            quietly(self.n, O.per_level(self.obj))
        self.changed()

    def store(self):
        o, auto = self.obj, O.loose_label(self.obj)
        speak = dutch if o.Label.startswith(O.loose_label(o, dutch)) and not self.new else T    # keep the language it has
        renamed = not (o.Label.startswith(auto) or speak is dutch or o.Label.startswith(T("Loose part")) or self.new)
        O.put(o, "PartKind", self.kind.currentData())
        for prop in ("CellsWide", "CellsDeep", "HeightU"):
            if self.fields[prop][0].good():
                O.put(o, prop, self.fields[prop][0].value())
        O.put(o, "StopSide", self.side.currentData())
        O.put(o, "PieceCount", self.n.value())
        O.put(o, "PrintWithRack", self.along.isChecked())
        if O.rack_of(o) is None:
            for prop, v in self.clicks.values().items():
                O.put(o, prop, v)
        label = O.loose_label(o, speak)
        if not renamed and not o.Label.startswith(label):
            o.Label = label
        self.saved.setText("")

    def show(self):
        o = self.obj
        by, fits, _ = shapes.LOOSE[o.PartKind]
        for prop, on in (("CellsWide", "beam" in by), ("CellsDeep", "depth" in by), ("HeightU", "height" in by),
                         ("StopSide", "side" in by)):
            for w in self.fields[prop][1:3]:
                w.setVisible(on)
        for prop, size in (("CellsWide", o.CellsWide * shapes.CELL), ("CellsDeep", o.CellsDeep * shapes.CELL),
                           ("HeightU", o.HeightU * shapes.UNIT)):
            self.fields[prop][3].setText("= %d mm" % size)
        self.clicks.show_only(fits, "side" in by)
        need = O.per_level(o)
        lines = [T("One rack needs %d of them." if o.PartKind in ("Foot", "Top grid") else "One level needs %d of them.", need)]
        if "side" in by:
            n = o.PieceCount
            left = {"Left": n, "Right": 0}.get(o.StopSide, n // 2)
            self.fields["PieceCount"][3].setText(T("= %d left, %d right", left, n - left))
            lines = [T("One level needs 4: 2 left and 2 right, seen from the handle.")]
        else:
            self.fields["PieceCount"][3].setText("")
        if o.PartKind == "Post":
            lines.append(T("Choose the height of the level that the posts stand in."))
        if o.PartKind == "Large corner stop":
            lines.append(T("For objects that nearly fill the rack, up to 108 mm deep in a rack of 3 cells deep."))
        if o.PartKind in ("Grid plate", "Middle piece", "Top grid", "Large corner stop"):
            lines.append(T("This part is new and not tested as a print yet."))
        self.info.setText("\n".join(lines))

    def save_file(self):
        self.rest.stop()
        self.check_all()
        self.refresh()
        self.saved.setText(save_parts(self.doc, O.part_keys(self.obj), self.obj.Label))


class PrintForm(Form):
    """Everything about printing: choose what, save the file. The parts lie beside the rack while the form is open.
    what: "rack", "test" or "loose"."""
    title, icon = "Print", "Print"

    def __init__(self, doc, rack, what="rack", levels=()):
        """levels: only these are ticked; none given means the whole rack."""
        self.rack, self.start, self.only = rack, what, list(levels)
        self.shown = {}
        super().__init__(doc, obj=rack)
        self.zoom()

    def build(self):
        self.whole = QtWidgets.QRadioButton(T("The rack, or only the levels you tick"))
        self.test = QtWidgets.QRadioButton(T("First a test piece, to try the clicks"))
        self.loose = QtWidgets.QRadioButton(T("Only my loose parts"))
        quietly({"rack": self.whole, "test": self.test, "loose": self.loose}[self.start], True)
        for w in (self.whole, self.test, self.loose):
            self.lay.addWidget(w)
            w.toggled.connect(self.changed)
            if w is self.whole:
                self.build_ticks()
        self.whole.setVisible(self.rack is not None)
        self.test.setVisible(self.rack is not None)
        self.loose.setVisible(bool(O.of_doc(self.doc, "LoosePart")))
        self.sum = text()
        self.lay.addWidget(self.sum)
        self.list = QtWidgets.QPlainTextEdit()
        self.list.setReadOnly(True)
        self.list.setMinimumHeight(170)
        self.lay.addWidget(self.list)
        self.save = save_button(self.save_file)
        self.lay.addWidget(self.save)
        self.saved = text()
        self.lay.addWidget(self.saved)
        self.first = self.clicks = None
        if self.rack is not None:
            self.more = Drawer(T("More options: clicks tighter or looser"))
            self.lay.addWidget(self.more)
            self.more.rows.addRow(text(T("Only needed if something in your test piece is too tight or too loose."), True))
            self.clicks = Clicks(self.rack, self.more.rows, self.changed)
            self.first = self.clicks.values()

    def build_ticks(self):
        """A tick for each level, and for what doesn't belong to one level."""
        self.ticks = {}                                 # name in PrintSet.LeftOut: check box
        self.choice = QtWidgets.QWidget()
        lay = QtWidgets.QVBoxLayout(self.choice)
        lay.setContentsMargins(22, 0, 0, 4)
        rows = []
        if self.rack is not None:
            rows = [(v.Name, v.Label, v in self.only) for v in O.levels_of(self.rack)]
            rows += [(O.FEET, T("Feet"), False)] if self.rack.Feet else []
            rows += [(O.TOP, T("Grid on top"), False)] if O.top_grid_units(self.rack) is not None else []
            rows += [(O.EXTRAS, T("Loose parts that go with the rack"), False)] if O.extras_of(self.rack) else []
        for name, label, on in rows:
            c = self.ticks[name] = QtWidgets.QCheckBox(label)
            c.setChecked(on or not self.only)
            c.toggled.connect(self.changed)
            lay.addWidget(c)
        self.lay.addWidget(self.choice)

    def file_name(self):
        """For example: rack, rack-level-2 or rack-level-1-3-feet."""
        if not self.whole.isChecked():
            return T("test piece" if self.test.isChecked() else "loose parts").replace(" ", "-")
        out = [T("rack")]
        if not all(c.isChecked() for c in self.ticks.values()):
            numbers = [str(v.LevelNumber) for v in O.levels_of(self.rack) if self.ticks[v.Name].isChecked()]
            out += [T("Level")] + numbers if numbers else []
            out += [T(text) for name, text in ((O.FEET, "Feet"), (O.TOP, "Grid on top"), (O.EXTRAS, "loose parts"))
                    if name in self.ticks and self.ticks[name].isChecked()]
        return "-".join(out).lower().replace(" ", "-")

    def sights(self):
        sets = [s for s, _ in self.shown.values() if s.ViewObject.Visibility]
        return ([self.rack] if self.rack is not None else []) + (sets or O.of_doc(self.doc, "LoosePart"))

    def refresh(self, *_):
        super().refresh()
        for s, _ in self.shown.values():
            if s.ViewObject.Visibility:
                O.put_beside(s)
        self.doc.recompute()
        self.look()

    def zoom(self):
        self.look(300)

    def chosen(self):
        """The class of the set to show, or None for the loose parts."""
        return O.PrintSet if self.whole.isChecked() else O.TestSet if self.test.isChecked() else None

    def store(self):
        if self.clicks:
            for prop, v in self.clicks.values().items():
                O.put(self.rack, prop, v)
        cls = self.chosen()
        if cls and cls not in self.shown:
            had = bool(O.of_rack(self.rack, cls.Type))
            self.shown[cls] = (O.make_set(self.rack, cls), had)
        for c, (s, _) in self.shown.items():
            s.ViewObject.Visibility = c is cls
        self.choice.setVisible(cls is O.PrintSet)
        if cls is O.PrintSet:
            O.put(self.shown[cls][0], "LeftOut", [n for n, c in self.ticks.items() if not c.isChecked()])
        self.saved.setText("")

    def keys(self):
        cls = self.chosen()
        if cls:
            return O.part_keys(self.shown[cls][0])
        return [k for o in O.of_doc(self.doc, "LoosePart") for k in O.part_keys(o)]

    def show(self):
        rows, total = output.parts_list(self.keys())
        self.save.setEnabled(bool(rows))
        self.sum.setText(T("%d pieces, about %.0f grams together (3 walls, 15%% infill, layers of 0.2 mm).",
                           sum(r[0] for r in rows), total))
        self.list.setPlainText("\n".join("%d x %s, %.0f g" % (n, name, max(1, n * g)) for n, name, g in rows))

    def save_file(self):
        self.refresh()
        self.saved.setText(save_parts(self.doc, self.keys(), self.file_name()))

    def getStandardButtons(self):
        v = QtWidgets.QDialogButtonBox.Close
        return v if not hasattr(v, "value") else v.value

    def reject(self):
        """Close: the parts beside the rack go away again, changed clicks stay."""
        self.timer.stop()
        now = self.clicks.values() if self.clicks else None
        seen = [s.Name for s, had in self.shown.values() if had]
        self.doc.abortTransaction()
        for n in seen:
            o = self.doc.getObject(n)
            if o is not None:
                o.ViewObject.Visibility = False
        if now != self.first:
            self.doc.openTransaction(T("Adjust clicks"))
            for prop, x in now.items():
                O.put(self.rack, prop, x)
        self.doc.recompute()
        if now != self.first:
            self.doc.commitTransaction()
        Gui.Control.closeDialog()
        return True

    accept = reject
