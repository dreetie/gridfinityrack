# -*- coding: utf-8 -*-
"""Small map of the baseplate. The rack on it can be dragged from cell to cell."""
from PySide import QtCore, QtGui, QtWidgets
from .i18n import T


class PlateMap(QtWidgets.QWidget):
    moved = QtCore.Signal(int, int)

    def __init__(self):
        super().__init__()
        self.n, self.start, self.size, self.other, self.holes = (1, 1), (0, 0), (1, 1), set(), set()
        self.grip = None
        self.setMouseTracking(True)
        self.setFocusPolicy(QtCore.Qt.StrongFocus)
        self.setToolTip(T("Drag the rack to its place. The arrow keys work too"))

    def set_map(self, n, start, size, other, holes):
        self.n, self.start, self.size, self.other, self.holes = n, start, size, other, holes
        self.cell = max(6, min(24, 270 // max(n[0], size[0]), 190 // max(n[1], size[1])))
        self.setMinimumSize(QtCore.QSize(self.cell * max(n[0], size[0]) + 4, self.cell * max(n[1], size[1]) + 4))
        self.setMaximumHeight(self.minimumHeight())
        self.update()

    def _rect(self, x, y, w=1, h=1):
        """Cells to pixels; y runs up, as in the 3D view from above."""
        c, rows = self.cell, max(self.n[1], self.size[1])
        return QtCore.QRectF(2 + x * c, 2 + (rows - y - h) * c, w * c, h * c)

    def _cell(self, pos):
        rows = max(self.n[1], self.size[1])
        return int((pos.x() - 2) // self.cell), int(rows - 1 - (pos.y() - 2) // self.cell)

    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        for i in range(self.n[0]):
            for j in range(self.n[1]):
                if (i, j) in self.holes:
                    continue
                p.setPen(QtGui.QPen(QtGui.QColor("#8c9094"), 1))
                p.setBrush(QtGui.QColor("#a8adb1" if (i, j) in self.other else "#dfe2e4"))
                p.drawRoundedRect(self._rect(i, j).adjusted(1, 1, -1, -1), 3, 3)
        r = self._rect(*self.start, *self.size)
        p.setPen(QtGui.QPen(QtGui.QColor("#c94f0c"), 2))
        p.setBrush(QtGui.QColor(255, 106, 26, 120))
        p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 4, 4)
        p.setPen(QtGui.QColor("#4a1c02"))
        p.drawText(r, QtCore.Qt.AlignCenter, T("rack"))

    def go_to(self, x, y):
        x = max(0, min(x, self.n[0] - self.size[0]))
        y = max(0, min(y, self.n[1] - self.size[1]))
        if (x, y) != tuple(self.start):
            self.start = (x, y)
            self.update()
            self.moved.emit(x, y)

    def mousePressEvent(self, e):
        c = self._cell(e.position())
        inside = all(0 <= c[k] - self.start[k] < self.size[k] for k in (0, 1))
        if not inside:                      # a click elsewhere brings the middle of the rack there
            self.go_to(c[0] - (self.size[0] - 1) // 2, c[1] - (self.size[1] - 1) // 2)
        self.grip = (c[0] - self.start[0], c[1] - self.start[1])
        self.setCursor(QtCore.Qt.ClosedHandCursor)

    def mouseMoveEvent(self, e):
        if self.grip is None:
            self.setCursor(QtCore.Qt.OpenHandCursor)
            return
        c = self._cell(e.position())
        self.go_to(c[0] - self.grip[0], c[1] - self.grip[1])

    def mouseReleaseEvent(self, _):
        self.grip = None
        self.setCursor(QtCore.Qt.OpenHandCursor)

    def keyPressEvent(self, e):
        k = QtCore.Qt
        d = {k.Key_Left: (-1, 0), k.Key_Right: (1, 0), k.Key_Up: (0, 1), k.Key_Down: (0, -1)}.get(e.key())
        if d is None:
            super().keyPressEvent(e)
        else:
            self.go_to(self.start[0] + d[0], self.start[1] + d[1])
