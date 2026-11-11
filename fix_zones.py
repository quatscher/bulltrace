import pcbnew
board = pcbnew.GetBoard()

def mm(v):
    return pcbnew.FromMM(v)

# ── Fix 1: AGND zone → solid pad connection (no thermal relief) ───────────────
for zone in board.Zones():
    net_name = zone.GetNetname()
    if net_name == "AGND":
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        zone.SetMinThickness(mm(0.2))
        print(f"AGND zone: set to solid pad connection")

# ── Fix 2: BOOST_FB — add track R3 pad1 → R2 pad2 ────────────────────────────
# R3 pad 1 at (19.175, 22), R2 pad 2 at (9.825, 27)
# Route via two segments: go left then down
boost_net = board.FindNet("/01_power_supply/BOOST_FB")
if boost_net:
    seg1 = pcbnew.PCB_TRACK(board)
    seg1.SetNet(boost_net)
    seg1.SetLayer(pcbnew.F_Cu)
    seg1.SetWidth(mm(0.2))
    seg1.SetStart(pcbnew.VECTOR2I(mm(19.175), mm(22)))
    seg1.SetEnd(pcbnew.VECTOR2I(mm(9.825), mm(22)))
    board.Add(seg1)

    seg2 = pcbnew.PCB_TRACK(board)
    seg2.SetNet(boost_net)
    seg2.SetLayer(pcbnew.F_Cu)
    seg2.SetWidth(mm(0.2))
    seg2.SetStart(pcbnew.VECTOR2I(mm(9.825), mm(22)))
    seg2.SetEnd(pcbnew.VECTOR2I(mm(9.825), mm(27)))
    board.Add(seg2)
    print("BOOST_FB: added L-shaped track R3.1 -> R2.2")
else:
    print("BOOST_FB net not found")

board.Save(board.GetFileName())
pcbnew.Refresh()
print("Done — press B to refill zones, then re-run DRC")
