"""
SOLACE - builds the 15 x 10 m test plan in Rhino.
Run in Rhino: type ScriptEditor, open this file, press Run.
Run it ONCE on an empty file (running twice draws everything twice).
"""
import rhinoscriptsyntax as rs

try:
    rs.UnitSystem(4, False)   # 4 = metres, do not rescale
except Exception:
    pass

layers = {
    "SOLACE_Walls":   (0, 0, 0),
    "SOLACE_Windows": (55, 138, 221),
    "SOLACE_Rooms":   (150, 150, 150),
    "SOLACE_Noise":   (216, 90, 48),
    "SOLACE_Quiet":   (29, 158, 117),
}
for name, col in layers.items():
    if not rs.IsLayer(name):
        rs.AddLayer(name, col)


def put(obj, layer):
    rs.ObjectLayer(obj, layer)


def rect(x1, y1, x2, y2, layer):
    pl = rs.AddPolyline([(x1, y1, 0), (x2, y1, 0), (x2, y2, 0), (x1, y2, 0), (x1, y1, 0)])
    put(pl, layer)


def line(x1, y1, x2, y2, layer):
    put(rs.AddLine((x1, y1, 0), (x2, y2, 0)), layer)


# ---- rooms (closed rectangles)
rect(0, 0, 7, 4, "SOLACE_Rooms")      # Room A
rect(7, 0, 15, 4, "SOLACE_Rooms")     # Room B
rect(0, 4, 15, 6, "SOLACE_Rooms")     # Corridor
rect(0, 6, 9, 10, "SOLACE_Rooms")     # Hall
rect(9, 6, 15, 10, "SOLACE_Rooms")    # Room C

# ---- walls (gaps are the doors)
walls = [
    (0, 0, 15, 0), (15, 0, 15, 10), (15, 10, 0, 10), (0, 10, 0, 0),   # outer
    (7, 0, 7, 4),                                                      # A | B
    (0, 4, 3, 4), (4, 4, 10, 4), (11, 4, 15, 4),                       # bottom rooms | corridor
    (0, 6, 3, 6), (5, 6, 11, 6), (12, 6, 15, 6),                       # corridor | top
    (9, 6, 9, 8), (9, 9, 9, 10),                                       # hall | Room C
]
for w in walls:
    line(w[0], w[1], w[2], w[3], "SOLACE_Walls")

# ---- windows
windows = [(2, 0, 5, 0), (9, 0, 12, 0), (2, 10, 7, 10), (15, 7, 15, 9)]
for w in windows:
    line(w[0], w[1], w[2], w[3], "SOLACE_Windows")

# ---- noise sources (for Person B) and quiet room
put(rs.AddPoint((11, 2, 0)), "SOLACE_Noise")
put(rs.AddPoint((4, 8, 0)), "SOLACE_Noise")
rect(10, 7, 14, 9, "SOLACE_Quiet")

rs.ZoomExtents()
print("SOLACE test plan built.")
