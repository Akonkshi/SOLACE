"""
SOLACE - builds the IMPROVED test plan, 20 m to the right of the original.
Run in Rhino: type ScriptEditor, open this file, press Run. Run it ONCE.

It draws on separate layers (SOLACE_Walls_v2 etc.), so you can select the
improved plan alone with SelLayer, without touching the original.

Changes compared with the original plan:
  1. The door from the corridor into Room B is widened from 1 m to 2 m
  2. The noise source in Room B moves from (11,2) to (13,1), away from the door
  3. A new quiet room is added in Room A
  4. (extra, helps your light map) the hall's north window is shortened
     from 5 m to 2 m. Set SHRINK_HALL_WINDOW = False to skip this.
"""
import rhinoscriptsyntax as rs

DX = 20.0                  # shift to the right, in metres
SHRINK_HALL_WINDOW = True

layers = {
    "SOLACE_Walls_v2":   (0, 0, 0),
    "SOLACE_Windows_v2": (55, 138, 221),
    "SOLACE_Rooms_v2":   (150, 150, 150),
    "SOLACE_Noise_v2":   (216, 90, 48),
    "SOLACE_Quiet_v2":   (29, 158, 117),
}
for name, col in layers.items():
    if not rs.IsLayer(name):
        rs.AddLayer(name, col)


def put(obj, layer):
    rs.ObjectLayer(obj, layer)


def rect(x1, y1, x2, y2, layer):
    x1, x2 = x1 + DX, x2 + DX
    pl = rs.AddPolyline([(x1, y1, 0), (x2, y1, 0), (x2, y2, 0), (x1, y2, 0), (x1, y1, 0)])
    put(pl, layer)


def line(x1, y1, x2, y2, layer):
    put(rs.AddLine((x1 + DX, y1, 0), (x2 + DX, y2, 0)), layer)


# ---- rooms (same as the original)
rect(0, 0, 7, 4, "SOLACE_Rooms_v2")      # Room A
rect(7, 0, 15, 4, "SOLACE_Rooms_v2")     # Room B
rect(0, 4, 15, 6, "SOLACE_Rooms_v2")     # Corridor
rect(0, 6, 9, 10, "SOLACE_Rooms_v2")     # Hall
rect(9, 6, 15, 10, "SOLACE_Rooms_v2")    # Room C

# ---- walls
walls = [
    (0, 0, 15, 0), (15, 0, 15, 10), (15, 10, 0, 10), (0, 10, 0, 0),   # outer
    (7, 0, 7, 4),                                                      # A | B
    (0, 4, 3, 4), (4, 4, 10, 4), (12, 4, 15, 4),                       # CHANGE 1: door at x=10-12 (was 10-11)
    (0, 6, 3, 6), (5, 6, 11, 6), (12, 6, 15, 6),                       # corridor | top
    (9, 6, 9, 8), (9, 9, 9, 10),                                       # hall | Room C
]
for w in walls:
    line(w[0], w[1], w[2], w[3], "SOLACE_Walls_v2")

# ---- windows
hall_window = (2, 10, 4, 10) if SHRINK_HALL_WINDOW else (2, 10, 7, 10)
windows = [(2, 0, 5, 0), (9, 0, 12, 0), hall_window, (15, 7, 15, 9)]
for w in windows:
    line(w[0], w[1], w[2], w[3], "SOLACE_Windows_v2")

# ---- noise sources
put(rs.AddPoint((13 + DX, 1, 0)), "SOLACE_Noise_v2")   # CHANGE 2: moved from (11,2)
put(rs.AddPoint((4 + DX, 8, 0)), "SOLACE_Noise_v2")

# ---- quiet rooms
rect(10, 7, 14, 9, "SOLACE_Quiet_v2")     # the original quiet room
rect(1, 1, 3, 3, "SOLACE_Quiet_v2")       # CHANGE 3: new quiet room in Room A

rs.ZoomExtents()
print("Improved plan built on the SOLACE_*_v2 layers.")
