# -*- coding: utf-8 -*-
"""Every text that the user reads, in English with the Dutch beside it, and the language setting.

The code uses the English text; T() looks up the Dutch one. To change the language for everyone, change DEFAULT.
On one computer: Tools > Edit parameters > BaseApp/Preferences/Mod/GridfinityRack, a text "Language" with nl or en.
A new language takes effect after a restart of FreeCAD. After a change in PROPERTIES run tools/build_translations.py.
"""
import os
import FreeCAD as App

DEFAULT = "en"
SETTINGS = "User parameter:BaseApp/Preferences/Mod/GridfinityRack"

DUTCH = {
    # ---- workbench and buttons
    "Gridfinity Stacking Rack": "Gridfinity Stapelrek",
    "Open, stackable levels on a Gridfinity grid": "Open, stapelbare etages op een Gridfinity-raster",
    "Stacking rack": "Stapelrek",
    "Make rack": "Rek maken",
    "Make a rack with a first level, on your baseplate if you have one":
        "Maak een rek met een eerste etage, op je baseplate als je er een hebt",
    "Add level": "Etage toevoegen",
    "Put a level on top": "Zet er een etage bovenop",
    "Loose part": "Los onderdeel",
    "Make one part on its own, such as posts or stops. Click a level first to copy its sizes":
        "Maak één onderdeel apart, zoals posten of aanslagen. Klik eerst een etage aan om haar maten over te nemen",
    "Edit": "Aanpassen",
    "Change your rack, a level or a loose part. Double-clicking works too":
        "Verander je rek, een etage of een los onderdeel. Dubbelklikken kan ook",
    "Print": "Printen",
    "See what to print and save it for your slicer": "Zie wat je moet printen en bewaar het voor je slicer",
    "Largest grid": "Grootste raster",
    "Free space": "Vrije ruimte",
    "Show or hide the grey block that stands for the room in every level":
        "Toon of verberg het grijze blok dat de ruimte in elke etage voorstelt",
    "Show or hide how many Gridfinity cells fit in every level":
        "Toon of verberg op elke etage hoeveel Gridfinity-vakjes erin passen",
    "Level up": "Etage omhoog",
    "Swap the chosen level with the one above it": "Wissel de gekozen etage met die erboven",
    "Level down": "Etage omlaag",
    "Swap the chosen level with the one below it": "Wissel de gekozen etage met die eronder",
    "Delete from rack": "Verwijderen",
    "Remove what you selected; the levels above it move down. Your own objects stay":
        "Haal weg wat je selecteerde; de etages erboven zakken mee. Je eigen objecten blijven staan",
    # ---- names in the tree
    "Rack": "Rek",
    "Level": "Etage",
    "Level %d": "Etage %d",
    "Level (gone)": "Etage (weg)",
    "Loose parts": "Losse onderdelen",
    "Print set": "Printset",
    "Test set": "Proefset",
    # ---- parts
    "Foot": "Voetje",
    "Post": "Post",
    "End piece": "Kopstuk",
    "Side beam": "Zijbalk",
    "Slat": "Lat",
    "Corner stop": "Hoekaanslag",
    "Large corner stop": "Grote hoekaanslag",
    "Side stop": "Zijaanslag",
    "Top grid": "Bovengrid",
    "Top grid %dx%d": "Bovengrid %dx%d",
    "Handle": "Handvat",
    "Grid plate": "Gridplaat",
    "Middle piece": "Middenstuk",
    "Post %dU": "Post %dU",
    "Side beam %d cells": "Zijbalk %d vakjes",
    "Side beam %d cells, slat in last slot": "Zijbalk %d vakjes, lat in laatste gleuf",
    "Grid plate %dx%d NEW": "Gridplaat %dx%d NIEUW",
    "End piece %d deep": "Kopstuk %d diep",
    "Middle piece %d deep NEW": "Middenstuk %d diep NIEUW",
    "Handle %d deep": "Handvat %d diep",
    "Slat %d deep": "Lat %d diep",
    "%d cells": "%d vakjes",
    "%d deep": "%d diep",
    "left": "links",
    "right": "rechts",
    "Left": "Links",
    "Right": "Rechts",
    "Left and right": "Links en rechts",
    "End pieces": "Kopstukken",
    "Side beams": "Zijbalken",
    "Slats": "Latten",
    "Stops": "Aanslagen",
    "Posts": "Posten",
    "Feet": "Voetjes",
    "%dx %s: about %.1f g each": "%dx %s: ongeveer %.1f g per stuk",
    # ---- form of the rack and its levels
    "Cells wide": "Vakjes breed",
    "Cells deep": "Vakjes diep",
    "Turn a quarter": "Draai een kwartslag",
    "rack": "rek",
    "Drag the rack to its place. The arrow keys work too": "Sleep het rek naar zijn plaats. De pijltjestoetsen werken ook",
    "Drag the rack to its place on your baseplate.": "Sleep het rek naar zijn plaats op je baseplate.",
    "Your baseplate is deeper than it is wide. Turn the rack if that suits you better.":
        "Je baseplate is dieper dan breed. Draai het rek als dat beter uitkomt.",
    "Which level": "Welke etage",
    "Height in U": "Hoogte in U",
    "What goes on it?": "Wat komt erop?",
    "Loose things, as large as fits": "Losse spullen, zo groot als past",
    "One object, made to measure": "Eén voorwerp, op maat",
    "Gridfinity bins (on a grid plate)": "Gridfinity-bins (op een gridplaat)",
    "New: not tested as a print yet": "Nieuw: nog niet als print getest",
    "Width": "Breedte",
    "Depth": "Diepte",
    "Height": "Hoogte",
    "%s in rack": "%s in rek",
    "Which object": "Welk voorwerp",
    "Type its size": "Maten intypen",
    "A copy of your object stands on the level and follows it. The original stays where you made it, hidden.":
        "Een kopie van je voorwerp staat op de etage en volgt ze. Het origineel blijft verborgen staan waar je het maakte.",
    "Choose it from the list, or click it in the 3D view and then on the button":
        "Kies het uit de lijst, of klik het aan in het 3D-beeld en dan op de knop",
    "Use the object that I clicked": "Gebruik het object dat ik aanklikte",
    "With handles": "Met handvaten",
    "Grid on top": "Grid bovenop",
    "A Gridfinity grid over the whole top of the rack, on 4 extra posts":
        "Een Gridfinity-grid over de hele bovenkant van het rek, op 4 extra posten",
    "The grid on top goes on racks up to 6 cells wide.": "Het grid bovenop kan op rekken tot 6 vakjes breed.",
    "The grid lies at %dU (%d mm above your baseplate). Racks with the same number of U form one grid.":
        "Het grid ligt op %dU (%d mm boven je baseplate). Rekken met evenveel U vormen samen één grid.",
    "%s: %dU, the same height.": "%s: %dU, even hoog.",
    "%s: %dU. Make a level here %dU higher to match it.": "%s: %dU. Maak hier een etage %dU hoger om gelijk te komen.",
    "%s: %dU. Make a level here %dU lower to match it.": "%s: %dU. Maak hier een etage %dU lager om gelijk te komen.",
    "It holds up to 2 kg spread out, or 1 kg in the middle. Don't lift the rack by this grid.":
        "Er mag tot 2 kg verdeeld op, of 1 kg in het midden. Til het rek niet op aan dit grid.",
    "Under the grid on top a level is at least %dU high.": "Onder het grid bovenop is een etage minstens %dU hoog.",
    "More options": "Meer opties",
    "Stands on": "Staat op",
    "Loose, without a baseplate": "Los, zonder baseplate",
    "These parts belong to it:": "Deze onderdelen horen erbij:",
    "First click your object in the 3D view, and then this button.":
        "Klik eerst je object aan in het 3D-beeld, en dan op deze knop.",
    "Your object needs a rack of %d x %d cells. I changed that.":
        "Je voorwerp vraagt een rek van %d x %d vakjes. Dat heb ik aangepast.",
    "Your object of %d x %d mm is too large for a rack.": "Je voorwerp van %d x %d mm is te groot voor een rek.",
    "Your object needs %dU, so that is how high I make the level.": "Je voorwerp heeft %dU nodig, dus zo hoog maak ik de etage.",
    "A rack of %d x %d cells is large enough": "Een rek van %d x %d vakjes is groot genoeg",
    "It is too large for any rack": "Het is te groot voor elk rek",
    "The grid plate is new and not tested as a print yet": "De gridplaat is nieuw en nog niet als print getest",
    "At this width the rack gets a support in the middle. It is new and not tested as a print yet":
        "Zo breed krijgt het rek vanzelf een steun in het midden. Die is nieuw en nog niet als print getest",
    "Lift these long levels one at a time, with at most %s kg in the middle or %s kg spread out":
        "Til deze lange etages één voor één op, met hoogstens %s kg in het midden of %s kg verdeeld",
    # ---- corrected numbers
    "A rack is at least 3 cells wide, otherwise there is no room between the corners.":
        "Een rek is minstens 3 vakjes breed, anders is er geen plaats tussen de hoeken.",
    "A rack goes up to 12 cells wide. Feel free to put a second one beside it.":
        "Een rek gaat tot 12 vakjes breed. Zet er gerust een tweede naast.",
    "Above 6 cells it goes by twos, because a support comes exactly in the middle.":
        "Boven 6 vakjes gaat het per twee, omdat er een steun precies in het midden komt.",
    "One side beam is 3 to 6 cells long. A wider rack uses two in a row.":
        "Eén zijbalk is 3 tot 6 vakjes lang. Een breder rek gebruikt er twee na elkaar.",
    "A rack is at least 3 cells deep, otherwise there is no room for the handle.":
        "Een rek is minstens 3 vakjes diep, anders is er geen plaats voor het handvat.",
    "A rack goes up to 5 cells deep. Need more? Put a second rack behind it.":
        "Een rek gaat tot 5 vakjes diep. Dieper nodig? Zet er een tweede rek achter.",
    "A level is at least 6U high, otherwise the handle is in the way.":
        "Een etage is minstens 6U hoog, anders zit het handvat in de weg.",
    "A level goes up to 21U high. Longer posts don't exist yet.":
        "Een etage gaat tot 21U hoog. Langere posten bestaan nog niet.",
    # ---- what fits, and which stops
    "%d x %d cells": "%d x %d vakjes",
    "2 times %d x %d cells": "2 keer %d x %d vakjes",
    "%s, with bins up to %dU high": "%s, met bins tot %dU hoog",
    "Room for %s": "Plaats voor %s",
    "%d x %d x %d mm fits in it": "Er past %d x %d x %d mm in",
    "%d x %d x %d mm fits across the middle, or %d x %d x %d mm in one half":
        "Er past %d x %d x %d mm in over het midden heen, of %d x %d x %d mm in een helft",
    ". On top it may be higher": ". Bovenop mag het hoger",
    "4 corner stops: they hold your object by its corners": "4 hoekaanslagen: ze houden je voorwerp bij de hoeken vast",
    "4 large corner stops: they hold your object by its corners, close to the edge of the rack":
        "4 grote hoekaanslagen: ze houden je voorwerp bij de hoeken vast, dicht tegen de rand van het rek",
    "4 side stops, because something this large fills the whole frame. For corner stops, choose one object made to measure":
        "4 zijaanslagen, want iets van die grootte vult het hele frame. Hoeken krijg je bij 'Eén voorwerp, op maat'",
    "4 side stops, no corner stops: %s. The side beams hold it front and back.":
        "4 zijaanslagen, geen hoeken: %s. De zijbalken houden het voor en achter tegen.",
    "corner stops go up to %d mm deep here, and your object is %s mm":
        "hoekaanslagen gaan hier tot %d mm diep, en je voorwerp is %s mm",
    "corner stops go up to %d mm wide here, and your object is %s mm":
        "hoekaanslagen gaan hier tot %d mm breed, en je voorwerp is %s mm",
    "your object is too large for corner stops in this rack": "je voorwerp is te groot voor hoekaanslagen in dit rek",
    " A rack of %d x %d cells does get them.": " In een rek van %d x %d vakjes krijg je ze wel.",
    "%g x %g mm doesn't fit: there is room for %g x %g mm": "%g x %g mm past er niet in: er is plaats voor %g x %g mm",
    " or, across the middle, %g x %g mm": " of, over het midden heen, %g x %g mm",
    "Smaller than 60 x 50 mm: the stops can't get close enough together to hold it":
        "Kleiner dan 60 x 50 mm: de aanslagen kunnen niet dicht genoeg bij elkaar om het vast te houden",
    "%g mm is too high: a level goes up to %dU": "%g mm is te hoog: een etage gaat tot %dU",
    "give a width, depth and height above 0": "vul een breedte, diepte en hoogte groter dan 0 in",
    "this level doesn't stand on a rack": "deze etage staat niet op een rek",
    "Your baseplate has %d x %d cells, so this rack of %d x %d sticks out":
        "Je baseplate heeft %d x %d vakjes. Dit rek van %d x %d steekt er dus over",
    "Your baseplate has no cell under one corner of the rack": "Onder een hoek van het rek heeft je baseplate geen vakje",
    "The cells of this baseplate are %g mm. The rack only fits cells of 42 mm":
        "De vakjes van deze baseplate zijn %g mm. Het rek past alleen op vakjes van 42 mm",
    # ---- form of a loose part
    "Part": "Onderdeel",
    "Cells long": "Vakjes lang",
    "Which side": "Welke kant",
    "How many": "Aantal",
    "One level needs %d of them.": "Eén etage heeft er %d nodig.",
    "One rack needs %d of them.": "Eén rek heeft er %d nodig.",
    "One level needs 4: 2 left and 2 right, seen from the handle.":
        "Eén etage heeft er 4 nodig: 2 links en 2 rechts, gezien vanaf het handvat.",
    "= %d left, %d right": "= %d links, %d rechts",
    "Choose the height of the level that the posts stand in.": "Kies de hoogte van de etage waar de posten in staan.",
    "This part is new and not tested as a print yet.": "Dit onderdeel is nieuw en nog niet als print getest.",
    "Also in the print file of the whole rack": "Ook mee in het printbestand van het hele rek",
    "For objects that nearly fill the rack, up to 108 mm deep in a rack of 3 cells deep.":
        "Voor voorwerpen die het rek bijna vullen, tot 108 mm diep in een rek van 3 vakjes diep.",
    # ---- printing
    "The rack, or only the levels you tick": "Het rek, of alleen de etages die je aanvinkt",
    "Loose parts that go with the rack": "Losse onderdelen die met het rek meegaan",
    "First a test piece, to try the clicks": "Eerst een proefstuk, om de klikjes te testen",
    "Only my loose parts": "Alleen mijn losse onderdelen",
    "%d pieces, about %.0f grams together (3 walls, 15%% infill, layers of 0.2 mm).":
        "%d stukken, samen ongeveer %.0f gram (3 wanden, 15%% vulling, lagen van 0,2 mm).",
    "Save print file...": "Bewaar printbestand...",
    "Save print file": "Bewaar printbestand",
    "Saved as %s. Open it in your slicer and let it arrange the parts.":
        "Bewaard als %s. Open het in je slicer en laat de stukken daar schikken.",
    " Your own print profile counts for everything; there are no settings in the file.":
        " Je eigen printprofiel geldt voor alles; er zitten geen instellingen in het bestand.",
    "Saving failed: %s": "Bewaren is niet gelukt: %s",
    "test piece": "proefstuk",
    "loose parts": "losse onderdelen",
    "More options: clicks tighter or looser": "Meer opties: klikjes strakker of losser",
    "Only needed if something in your test piece is too tight or too loose.":
        "Alleen nodig als iets in je proefstuk te strak of te los zit.",
    "Everything back to default": "Alles terug op standaard",
    "Default %g mm": "Standaard %g mm",
    "Adjust clicks": "Klikjes bijstellen",
    "Light": "Licht",
    "Medium": "Midden",
    "Firm": "Stevig",
    "No spring": "Zonder veer",
    # ---- sizes of the clicks
    "Room around the object, per side": "Speling rond het voorwerp, per kant",
    "Play of the side beam in the end piece": "Speling van de zijbalk in het kopstuk",
    "Squeeze ribs of the side beam": "Klemribbels van de zijbalk",
    "Click nose of the side beam": "Kliknok van de zijbalk",
    "Socket for post and foot": "Steekgat voor post en voetje",
    "Click lip of the post": "Kliklip van de post",
    "Loose pin on post and foot": "Losse pen op post en voetje",
    "Tooth of the slat": "Tand van de lat",
    "Thickness of the slat's spring strip": "Dikte van de veerstrip van de lat",
    "Sideways play of the stop": "Speling van de aanslag opzij",
    "Click nose of the handle": "Klikneus van het handvat",
    "Squeeze ribs of the handle": "Klemribbels van het handvat",
    "Larger = looser": "Groter = losser",
    "Larger = wobbles less": "Groter = wiebelt minder",
    "Larger = grips further": "Groter = grijpt verder",
    "Smaller = tighter": "Kleiner = strakker",
    "Larger = tighter": "Groter = strakker",
    "Deeper = sits firmer": "Dieper = zit vaster",
    "Thinner = easier to lift": "Dunner = lichter te heffen",
    "Larger = firmer": "Groter = vaster",
    "More = wobbles less": "Meer = wiebelt minder",
}

# FreeCAD's own property editor: group names, and property names as it shows them, with spaces. It looks these up
# through Qt, for the objects of every workbench, so none of them may be a word that others use for a property.
PROPERTIES = {
    "Rack size": "Maat van het rek", "Rack parts": "Onderdelen van het rek", "Rack clicks": "Klikjes van het rek",
    "Rack display": "Weergave van het rek", "Rack result": "Resultaat van het rek", "Rack print": "Printen van het rek",
    "Level place": "Plaats van de etage", "Object in the level": "Voorwerp in de etage", "Loose part": "Los onderdeel",
    "Cells Wide": "Vakjes breed", "Cells Deep": "Vakjes diep", "Start X": "Eerste vakje X", "Start Y": "Eerste vakje Y",
    "Turned": "Gedraaid", "Feet": "Voetjes", "Top Grid": "Grid bovenop", "Stop Type": "Soort aanslag", "Show Largest Grid": "Toon grootste raster", "Show Free Space": "Toon vrije ruimte",
    "Object Clearance": "Speling voorwerp", "Beam Play": "Speling balk", "Beam Rib": "Rib balk", "Beam Nose": "Nok balk",
    "Socket Hole": "Steekgat", "Post Nose": "Neus post", "Pin Size": "Penmaat", "Slat Tooth": "Tand lat",
    "Slat Spring": "Veer lat", "Stop Play": "Speling aanslag", "Handle Nose": "Neus handvat", "Handle Rib": "Klem handvat",
    "Stands On": "Staat op", "Level Number": "Nummer", "Has Level Above": "Etage erboven", "Height U": "Hoogte in U",
    "Filling": "Invulling", "Exact Size": "Exacte maat", "Object Width": "Breedte voorwerp", "Object Depth": "Diepte voorwerp",
    "Object Height": "Hoogte voorwerp", "Own Objects": "Eigen objecten", "End Pieces": "Kopstukken", "Side Beams": "Zijbalken",
    "Slats": "Latten", "Stops": "Aanslagen", "Handles": "Handvaten", "Posts": "Posten", "Actual U": "Werkelijke U",
    "Largest Grid": "Grootste raster", "Rack": "Rek", "Part Kind": "Soort onderdeel", "Stop Side": "Kant",
    "Piece Count": "Aantal", "Print With Rack": "Mee met het rek", "Contents": "Inhoud", "Parts List": "Stuklijst",
    "Total Grams": "Totaal gram",
}


def language():
    return App.ParamGet(SETTINGS).GetString("Language", DEFAULT)


def T(text, *args):
    """The text in the user's language, with the arguments filled in."""
    if language() == "nl":
        text = DUTCH.get(text, text)
    return text % args if args else text


def dutch(text, *args):
    """The Dutch text, for names in racks that were made in Dutch."""
    text = DUTCH.get(text, text)
    return text % args if args else text


def every(text):
    """The text in all languages, to recognise names in files that were made in another one."""
    return {text, DUTCH.get(text, text)}


_translator = None


def install():
    """Let FreeCAD's property editor show the property names in the user's language too."""
    global _translator
    from PySide import QtCore
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "translations",
                        "properties_%s.qm" % language())
    if _translator is None and os.path.exists(path):
        _translator = QtCore.QTranslator()
        if _translator.load(path):
            QtCore.QCoreApplication.installTranslator(_translator)
