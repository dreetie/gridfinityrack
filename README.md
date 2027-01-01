# Gridfinity Stacking Rack

A FreeCAD workbench that designs an open, stackable rack on a Gridfinity grid, for things that are too big for a bin.
Each level gets the size of what stands on it, lifts off without tools, and prints without supports.

Needs FreeCAD 26.3. Older versions are not tested.

## Install
**With the Addon Manager:** open its settings, add `https://github.com/dreetie/gridfinityrack` with branch `main` under
*Custom repositories*, then install **Gridfinity Stacking Rack** and restart FreeCAD.

**By hand:** type `App.getUserAppDataDir()` in FreeCAD's Python console. That shows FreeCAD's folder on your system. Put this
repository in its `Mod` folder as `Mod/GridfinityRack`, so that `Mod/GridfinityRack/package.xml` exists, and restart FreeCAD.

Then choose **Gridfinity Stacking Rack** in the list of workbenches.

## How it works
1. **Make rack**, then OK. If your document has a baseplate, the rack goes on it.
2. **Add level**, then OK.
3. **Print**, then **Save print file**. Your slicer arranges the parts.
   Tick the levels you want to print. Select a level first, and only that one is ticked.

**Edit** (or a double click) changes a rack that is already there.

## Your own object on a level
Choose **One object, made to measure** on any level and pick your object from the list. You can also click it in the 3D view first.
A linked copy stands on the level, in the middle, and follows every change. Your original stays where you made it and is hidden;
change the original and the copy and the level change too. The same object can stand on several levels.

## More
- **Grid on top**: a grid over the whole top, with its 4 posts, for racks up to 6 cells wide. Racks with the same number of U
  join into one grid. It is calculated for up to 2 kg spread out, or 1 kg in the middle. Don't lift the rack by this grid.
- **Free space**: shows or hides the grey block that stands for the room in a level. It is never printed.
- **Loose part**: one part on its own, with its own print file. Works without a rack too.
- Using a rack in an Assembly: put the rack, its levels and the copies in one Part, and add that Part to the Assembly.
- Print files hold only shapes, names and places. Your own print profile counts for everything.

## Good to know
- The grid on top, the grid plate and the support in the middle are calculated but never printed yet.
- A low curved rest behind each lip of the side beams keeps the lip from folding over. A level for the widest objects has a slat
  in the last slot, where the rest would be in the way, so its side beams come without. This rest was never printed yet.
- The stops have teeth that stand in slots of the slat. Lift a stop about 1.5 mm to slide it. The weight of your object keeps it
  in its slot; an empty level has loose stops. Too tight or too loose? Change "Sideways play of the stop".
- Slats and stops of version 3.6 and older have shallow notches and ridges. They don't work together with the new ones.
- The handles are on the short sides. With two racks against each other there you can't reach them: slide one away first.
- The slats and the grid plate only go in while the side beams are loose: hook them between the two beams first.
- What a rack can carry is calculated, not measured, and depends on your print. Try it with your own load first, keep the rack on
  a flat surface, and lift long levels one at a time.
- Weights are for PETG with 3 walls, 15% infill and layers of 0.2 mm.
- Dutch interface: Tools > Edit parameters > BaseApp/Preferences/Mod/GridfinityRack, add a text `Language` with the value `nl`,
  and restart FreeCAD.

The shapes are in `gridfinity_rack/shapes.py`, the stops in `stops.py` and the texts in `i18n.py`.

## Credits and license
Made by dreetie with Claude. Gridfinity was invented by Zack Freedman; this is an independent project that fits his system.
MIT license, see `LICENSE`. Use it, change it, share it.
