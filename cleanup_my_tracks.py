import pcbnew
board = pcbnew.GetBoard()

def mm(v):
    return pcbnew.FromMM(v)

def approx(a, b, tol=0.01):
    return abs(pcbnew.ToMM(a) - b) < tol

# Tracks I added in fix_connections.py, fix_connections2.py, fix_zones.py
# Identified by exact start/end coordinates
my_tracks = [
    # fix_connections.py - AGND stitching
    ("AGND", pcbnew.F_Cu, 10.16, 49,    12.51, 49),
    ("AGND", pcbnew.F_Cu, 10.16, 57,    12.51, 57),
    ("AGND", pcbnew.F_Cu, 12.51, 49,    12.51, 57),
    ("AGND", pcbnew.F_Cu,  8.0,  47,    12.51, 49),
    ("AGND", pcbnew.F_Cu,  8.0,  47,     8.0,  40),
    ("AGND", pcbnew.F_Cu, 54.85, 53,    54.85, 54),
    ("AGND", pcbnew.F_Cu, 54.85, 54,    59.15, 54),
    ("AGND", pcbnew.F_Cu, 50.48, 58,    54.85, 58),
    ("AGND", pcbnew.F_Cu, 54.85, 58,    54.85, 54),
    # fix_connections.py - DGND stitching
    ("DGND", pcbnew.B_Cu, 67.0,  43.0,  65.0,  43.0),
    ("DGND", pcbnew.B_Cu, 65.0,  43.0,  65.0,  40.0),
    ("DGND", pcbnew.F_Cu, 66.48, 47.51, 71.13, 48.18),
    ("DGND", pcbnew.F_Cu, 74.48, 48.0,  71.96, 48.18),
    ("DGND", pcbnew.B_Cu, 79.16, 24.61, 74.48, 24.61),
    ("DGND", pcbnew.B_Cu, 74.48, 24.61, 74.48, 32.0),
    # fix_connections2.py
    ("DGND", pcbnew.F_Cu, 63.75, 12.75, 69.26,  9.89),
    ("AGND", pcbnew.F_Cu, 55.48, 48.0,  55.48, 53.0),
    ("AGND", pcbnew.F_Cu, 55.48, 53.0,  54.85, 53.0),
    ("AGND", pcbnew.F_Cu,  5.0,  45.0,  64.0,  45.0),
    ("AGND", pcbnew.F_Cu, 10.0,  45.0,  10.0,  47.0),
    ("AGND", pcbnew.F_Cu, 18.0,  45.0,  18.0,  47.0),
    ("AGND", pcbnew.F_Cu, 27.0,  45.0,  27.0,  47.0),
    ("AGND", pcbnew.F_Cu, 36.0,  45.0,  36.0,  47.0),
    ("AGND", pcbnew.F_Cu, 45.0,  45.0,  45.0,  47.0),
    ("AGND", pcbnew.F_Cu, 55.0,  45.0,  55.0,  47.0),
    ("AGND", pcbnew.F_Cu, 62.0,  45.0,  62.0,  47.0),
    # fix_zones.py - BOOST_FB
    ("/01_power_supply/BOOST_FB", pcbnew.F_Cu, 19.175, 22,  9.825, 22),
    ("/01_power_supply/BOOST_FB", pcbnew.F_Cu,  9.825, 22,  9.825, 27),
]

removed = 0
to_remove = []
for track in board.GetTracks():
    if not isinstance(track, pcbnew.PCB_TRACK):
        continue
    sx = track.GetStart().x
    sy = track.GetStart().y
    ex = track.GetEnd().x
    ey = track.GetEnd().y
    layer = track.GetLayer()
    for net, lyr, x1, y1, x2, y2 in my_tracks:
        if layer != lyr:
            continue
        if ((approx(sx, x1) and approx(sy, y1) and approx(ex, x2) and approx(ey, y2)) or
            (approx(sx, x2) and approx(sy, y2) and approx(ex, x1) and approx(ey, y1))):
            to_remove.append(track)
            break

# Also remove vias I added
for item in board.GetTracks():
    if isinstance(item, pcbnew.PCB_VIA):
        px = pcbnew.ToMM(item.GetPosition().x)
        py = pcbnew.ToMM(item.GetPosition().y)
        if (abs(px - 64.0) < 0.01 and abs(py - 13.0) < 0.01 and item.GetNetname() == "DGND"):
            to_remove.append(item)
        if (abs(px - 74.48) < 0.01 and abs(py - 32.0) < 0.01 and item.GetNetname() == "DGND"):
            to_remove.append(item)

for item in to_remove:
    board.Remove(item)
    removed += 1

board.Save(board.GetFileName())
pcbnew.Refresh()
print(f"Removed {removed} items. Press B to refill zones.")
