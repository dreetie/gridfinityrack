#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Writes translations/properties_nl.qm from the table in i18n.py. Needs Qt's lrelease.
Usage: python3 build_translations.py [path of lrelease]"""
import os
import subprocess
import sys
import tempfile
import types
from xml.sax.saxutils import escape

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.modules["FreeCAD"] = types.ModuleType("FreeCAD")          # i18n only needs it inside FreeCAD
sys.path.insert(0, os.path.join(root, "gridfinity_rack"))
sys.dont_write_bytecode = True
import i18n  # noqa: E402

rows = "".join("<message><source>%s</source><translation>%s</translation></message>" % (escape(a), escape(b))
               for a, b in i18n.PROPERTIES.items())
with tempfile.TemporaryDirectory() as tmp:
    ts = os.path.join(tmp, "nl.ts")
    with open(ts, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?><!DOCTYPE TS><TS version="2.1" language="nl"><context>'
                "<name>App::Property</name>%s</context></TS>" % rows)
    out = os.path.join(root, "translations", "properties_nl.qm")
    subprocess.run([sys.argv[1] if len(sys.argv) > 1 else "lrelease", ts, "-qm", out], check=True)
