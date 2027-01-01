# -*- coding: utf-8 -*-
"""Gridfinity stacking rack, a FreeCAD workbench.

shapes.py     the shapes of the parts and the rules that place them (change a part here)
stops.py      the stops, with a list of the corner stops that exist
objects.py    the parametric document objects
plate.py      finds the cells of a baseplate
forms.py      the forms; plate_map.py is the little map in them
commands.py   the buttons
output.py     flat layout, parts list and export
view.py       how the objects look in the 3D view and the tree
i18n.py       every text that the user reads, in English and Dutch, and the language setting
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONS = os.path.join(ROOT, "icons")
__version__ = "3.7.1"


def icon(name):
    return os.path.join(ICONS, name + ".svg")
