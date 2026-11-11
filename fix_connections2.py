import pcbnew
board = pcbnew.GetBoard()

def mm(v):
    return pcbnew.FromMM(v)

def track(net_name, layer, x1, y1, x2, y2, width=0.2):
    net = board.FindNet(net_name)
    if net is None:
        print(f"Net not found: {net_name}"); return
    t = pcbnew.PCB_TRACK(board)
    t.SetNet(net)
    t.SetLayer(layer)
    t.SetWidth(mm(width))
    t.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    t.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
    board.Add(t)

def add_via(net_name, x, y, drill=0.3, size=0.6):
    net = board.FindNet(net_name)
    if net is None:
        print(f"Net not found: {net_name}"); return
    v = pcbnew.PCB_VIA(board)
    v.SetNet(net)
    v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    v.SetDrillDefault()
    v.SetWidth(mm(size))
    v.SetDrill(mm(drill))
    board.Add(v)

# ── Fix 1: DGND track gap near U4 (63.75,12.75) <-> (69.26,9.89) ─────────────
track("DGND", pcbnew.F_Cu, 63.75, 12.75, 69.26, 9.89)
print("DGND: bridged track gap near U4")

# ── Fix 2: C_avdd_byp1.2 AGND at (55.48, 48) → connect to nearby AGND ────────
# Connect to U10 pad 3 AGND at (54.85, 53) via vertical track
track("AGND", pcbnew.F_Cu, 55.48, 48.0, 55.48, 53.0)
track("AGND", pcbnew.F_Cu, 55.48, 53.0, 54.85, 53.0)
print("AGND: C_avdd_byp1.2 connected to U10 pad3")

# ── Fix 3: AGND zone fragmentation — add horizontal spine track ───────────────
# A horizontal AGND trunk along Y=45 spanning X=5..64 to merge zone islands
track("AGND", pcbnew.F_Cu,  5.0, 45.0, 64.0, 45.0, width=0.5)
print("AGND: horizontal spine track added at Y=45")

# Add vias to connect any isolated F.Cu AGND islands to the spine
for x in [10, 18, 27, 36, 45, 55, 62]:
    track("AGND", pcbnew.F_Cu, x, 45.0, x, 47.0)

board.Save(board.GetFileName())
pcbnew.Refresh()
print("Done — press B, then re-run DRC")
