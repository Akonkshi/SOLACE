#! python3
"""SOLACE button: one click from a drawn plan to a sensory map, no Grasshopper needed.

Run it with the SOLACE alias (set up by install_solace.py), a toolbar button, or
    _-RunPythonScript "path\\to\\SOLACE_repo\\scripts\\solace.py"

1. The first time, it creates the five SOLACE layers. Draw your plan on them.
2. Press SOLACE again. It asks who the space is for, runs the same three scripts as
   SOLACE.gh, and draws the result on the "SOLACE results" layer:
       Map           the coloured sensory map on the floor
       Warnings      violet circles where it is busy and far from quiet
       Room scores   a dot in each room with its mean load
       3D landscape  the same map raised as a landscape, with walls (off by default)
3. The command line prints the mean load, the warning count and the worst room.
Press it again after changing the plan; the old result is replaced.
"""
import os
import sys

import Rhino
import scriptcontext as sc
import System.Drawing as SD

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
SRCS = os.path.normpath(os.path.join(HERE, "..", "srcs"))

PLAN_LAYERS = [("SOLACE_Rooms", (150, 150, 150)), ("SOLACE_Walls", (0, 0, 0)),
               ("SOLACE_Windows", (55, 138, 221)), ("SOLACE_Noise", (216, 90, 48)),
               ("SOLACE_Quiet", (29, 158, 117))]
RESULTS = "SOLACE results"
SUB = {"map": ("Map", (200, 200, 210), True), "warn": ("Warnings", (81, 87, 214), True),
       "rooms": ("Room scores", (52, 55, 72), True), "land": ("3D landscape", (180, 180, 190), False)}
PROFILES = [("Balanced", "balanced"), ("NoiseSensitive", "noise_sensitive"),
            ("LightSensitive", "light_sensitive"), ("NeedsRefuge", "needs_refuge")]
SHOWS = ["Score", "Exposure", "Glare", "Noise", "Escape"]
VIEWS = ["Map", "Landscape"]


# ------------------------------------------------------------------ layers
def layer_index(doc, path, rgb, parent=None, visible=True):
    idx = doc.Layers.FindByFullPath(path, -1)
    if idx >= 0:
        return idx
    lay = Rhino.DocObjects.Layer()
    lay.Name = path.split("::")[-1]
    lay.Color = SD.Color.FromArgb(*rgb)
    lay.IsVisible = visible
    if parent is not None:
        lay.ParentLayerId = doc.Layers[parent].Id
    return doc.Layers.Add(lay)


def objects_on(doc, name):
    idx = doc.Layers.FindByFullPath(name, -1)
    if idx < 0:
        return []
    return [o for o in doc.Objects.FindByLayer(doc.Layers[idx]) or [] if not o.IsDeleted]


def read_plan(doc):
    def crv(n):
        return [o.Geometry for o in objects_on(doc, n) if isinstance(o.Geometry, Rhino.Geometry.Curve)]
    noise = [o.Geometry.Location for o in objects_on(doc, "SOLACE_Noise")
             if isinstance(o.Geometry, Rhino.Geometry.Point)]
    return crv("SOLACE_Rooms"), crv("SOLACE_Walls"), crv("SOLACE_Windows"), noise, crv("SOLACE_Quiet")


# ------------------------------------------------------------------ run the three SOLACE scripts
def run(script, inputs):
    """Run one of the SOLACE component scripts with these inputs; return its variables."""
    path = os.path.join(SRCS, script)
    with open(path, encoding="utf-8") as f:
        code = compile(f.read(), path, "exec")
    ns = {"__name__": "solace_" + script.split(".")[0], "__file__": path}
    ns.update(inputs)
    exec(code, ns)
    return ns


def analyse(rooms, walls, windows, noise, quiet, profile, show):
    a = run("light_sight_1_analysis.py", {"rooms": rooms, "walls": walls, "windows": windows,
                                          "spacing": 0.5, "rays": 24})
    grid = {k: a[k] for k in ("pts", "nu", "nv", "inside", "exposure", "glare")}
    b_in = dict(grid, walls=walls, noise=noise, quiet=quiet, rooms=rooms, preset=profile)
    for k in ("w_exposure", "w_glare", "w_noise", "w_escape", "half_dist", "wall_pass", "far_walk",
              "warn_score", "warn_dist"):
        b_in[k] = None                                 # None = the script's default
    b = run("sound_refuge.py", b_in)
    v = run("light_sight_2_visuals.py", dict(grid, score=b["score"], warnings=b["warnings"], walls=walls,
                                             noise_load=b["noise_load"], escape=b["escape"], show=show,
                                             vmax=0.7, height=4.0, contour=0.25))
    return a, b, v


# ------------------------------------------------------------------ draw the result
def clear(doc, idx):
    for o in doc.Objects.FindByLayer(doc.Layers[idx]) or []:
        doc.Objects.Delete(o, True)


def attrs(idx, rgb=None):
    at = Rhino.DocObjects.ObjectAttributes()
    at.LayerIndex = idx
    if rgb:
        at.ColorSource = Rhino.DocObjects.ObjectColorSource.ColorFromObject
        at.ObjectColor = SD.Color.FromArgb(*rgb)
    return at


def room_dots(doc, idx, rooms, report):
    """A text dot in each room: 'Room 3 · 0.41'. report lines look like 'Room 3: mean 0.41, ...'."""
    means = {}
    for line in report:
        try:
            name, rest = line.split(":", 1)
            means[int(name.split()[-1]) - 1] = float(rest.split("mean")[1].split(",")[0])
        except Exception:
            pass
    for r, c in enumerate(rooms):
        if r not in means:
            continue
        amp = Rhino.Geometry.AreaMassProperties.Compute(c)
        if amp is None:
            continue
        dot = Rhino.Geometry.TextDot("Room {}  {:.2f}".format(r + 1, means[r]), amp.Centroid)
        doc.Objects.AddTextDot(dot, attrs(idx))


def draw(doc, rooms, b, v, view):
    top = layer_index(doc, RESULTS, (98, 104, 222))
    L = {k: layer_index(doc, RESULTS + "::" + n, rgb, top, vis) for k, (n, rgb, vis) in SUB.items()}
    for idx in L.values():
        clear(doc, idx)
    if v.get("mesh") is not None:
        doc.Objects.AddMesh(v["mesh"], attrs(L["map"]))
    for c in v.get("circles", []):
        doc.Objects.AddCircle(c, attrs(L["warn"], (81, 87, 214)))
    room_dots(doc, L["rooms"], rooms, b.get("report", []))
    if v.get("landscape") is not None:
        doc.Objects.AddMesh(v["landscape"], attrs(L["land"]))
    for c in v.get("rings", []):
        doc.Objects.AddCircle(c, attrs(L["land"], (81, 87, 214)))
    for ln in v.get("beacons", []):
        doc.Objects.AddLine(ln, attrs(L["land"], (81, 87, 214)))
    for c in v.get("contours", []):
        doc.Objects.AddCurve(c, attrs(L["land"], (255, 255, 255)))
    for s in v.get("walls3d", []):
        doc.Objects.AddSurface(s, attrs(L["land"], (235, 235, 240)))
    # Map view: the flat map and circles. Landscape view: the 3D landscape instead.
    flat = view == "Map"
    for k, on in (("map", flat), ("warn", flat), ("rooms", True), ("land", not flat)):
        lay = doc.Layers[L[k]]
        lay.IsVisible = on
        lay.SetPersistentVisibility(on)
        doc.Layers.Modify(lay, L[k], True)


def shade(doc):
    """The map's colours only show in a shaded view: switch wireframe views to Shaded."""
    shaded = Rhino.Display.DisplayModeDescription.FindByName("Shaded")
    for view in doc.Views:
        vp = view.ActiveViewport
        if shaded and vp.DisplayMode and vp.DisplayMode.EnglishName == "Wireframe":
            vp.DisplayMode = shaded


# ------------------------------------------------------------------ the command
def ask(state):
    """Command-line options: who it is for, what to show, map or landscape. Enter to run."""
    go = Rhino.Input.Custom.GetOption()
    go.SetCommandPrompt("SOLACE: who is this space for? Press Enter to run")
    go.AcceptNothing(True)
    while True:
        go.ClearCommandOptions()
        o_who = go.AddOptionList("For", [p[0] for p in PROFILES], state["who"])
        o_show = go.AddOptionList("Show", SHOWS, state["show"])
        o_view = go.AddOptionList("View", VIEWS, state["view"])
        r = go.Get()
        if r == Rhino.Input.GetResult.Nothing:
            return True
        if r != Rhino.Input.GetResult.Option:
            return False
        i = go.Option().Index
        if i == o_who:
            state["who"] = go.Option().CurrentListOptionIndex
        elif i == o_show:
            state["show"] = go.Option().CurrentListOptionIndex
        elif i == o_view:
            state["view"] = go.Option().CurrentListOptionIndex


def main(interactive=True, who=None, show=0, view=0):
    doc = Rhino.RhinoDoc.ActiveDoc
    made = [n for n, rgb in PLAN_LAYERS if doc.Layers.FindByFullPath(n, -1) < 0]
    for n, rgb in PLAN_LAYERS:
        layer_index(doc, n, rgb)
    rooms, walls, windows, noise, quiet = read_plan(doc)
    if not rooms or not walls:
        msg = ("SOLACE: I made the five SOLACE layers. " if made else "SOLACE: ") + \
              "Draw your plan on them (closed room outlines on SOLACE_Rooms, wall lines on SOLACE_Walls, " \
              "windows, noise points and quiet rooms), then run SOLACE again."
        print(msg)
        return None

    state = sc.sticky.setdefault("solace_button", {"who": 0, "show": 0, "view": 0})
    if who is not None:
        state.update(who=who, show=show, view=view)
    if interactive and not ask(state):
        print("SOLACE: cancelled.")
        return None

    Rhino.RhinoApp.SetCommandPrompt("SOLACE: working...")
    a, b, v = analyse(rooms, walls, windows, noise, quiet, PROFILES[state["who"]][1], state["show"])
    rec = doc.BeginUndoRecord("SOLACE")
    try:
        draw(doc, rooms, b, v, VIEWS[state["view"]])
    finally:
        doc.EndUndoRecord(rec)
    shade(doc)
    doc.Views.Redraw()

    warn = sum(1 for w in b["warnings"] if w)
    worst = b["report"][0].split(",")[0] if b.get("report") else ""
    msg = "SOLACE ({}): mean load {:.2f}, {} warning spots{}. {} noise sources, {} quiet rooms. " \
          "Results are on the '{}' layer.".format(
              PROFILES[state["who"]][0], b["mean_score"], warn,
              (", worst: " + worst.replace(": mean", " (mean") + ")") if worst else "",
              len(noise), len(quiet), RESULTS)
    if not quiet:
        msg += " No quiet rooms drawn: every point counts as far from quiet."
    print(msg)
    return b


if not globals().get("SOLACE_NO_AUTORUN"):     # tests import this file without running it
    main()
