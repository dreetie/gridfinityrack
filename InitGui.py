# -*- coding: utf-8 -*-
import FreeCADGui as Gui


class GridfinityRackWorkbench(Gui.Workbench):
    # FreeCAD runs this file with its own scopes, so the class imports what it needs itself
    from gridfinity_rack import icon as _icon
    from gridfinity_rack.i18n import T as _T
    MenuText = _T("Gridfinity Stacking Rack")
    ToolTip = _T("Open, stackable levels on a Gridfinity grid")
    Icon = _icon("Rack")

    def Initialize(self):
        from gridfinity_rack import commands as c, i18n
        i18n.install()
        c.register()
        title = i18n.T("Stacking rack")
        self.appendToolbar(title, c.names(c.BUTTONS))
        self.appendMenu(title, c.names(c.BUTTONS) + ["Separator"] + c.names(c.MORE))

    def Activated(self):
        """Show the names under the buttons."""
        import FreeCADGui
        from PySide import QtCore, QtWidgets
        from gridfinity_rack.i18n import T

        def names():
            for t in FreeCADGui.getMainWindow().findChildren(QtWidgets.QToolBar):
                if t.objectName() == T("Stacking rack"):
                    t.setToolButtonStyle(QtCore.Qt.ToolButtonTextUnderIcon)
        names()
        QtCore.QTimer.singleShot(0, names)

    def ContextMenu(self, recipient):
        from gridfinity_rack import commands as c
        from gridfinity_rack.i18n import T
        self.appendContextMenu(T("Stacking rack"), ["GridfinityRack_Edit"] + c.names(c.MORE))

    def GetClassName(self):
        return "Gui::PythonWorkbench"


Gui.addWorkbench(GridfinityRackWorkbench())
