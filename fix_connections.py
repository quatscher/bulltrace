import pcbnew
board = pcbnew.GetBoard()

def mm(v):
    return pcbnew.FromMM(v)

def track(net_name, layer, x1, y1, x2, y2, width=0.2):
    net = board.FindNet(net_name)
    if net is None:
        print(f"Net not found: {net_name}")
        return
    t = pcbnew.PCB_TRACK(board)
    t.SetNet(net)
    t.SetLayer(layer)
    t.SetWidth(mm(width))
    t.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    t.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
    board.Add(t)

def via(net_name, x, y, drill=0.3, size=0.6):
    net = board.FindNet(net_name)
    if net is None:
        print(f"Net not found: {net_name}")
        return
    v = pcbnew.PCB_VIA(board)
    v.SetNet(net)
    v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    v.SetDrillDefault()
    v.SetWidth(mm(size))
    v.SetDrill(mm(drill))
    board.Add(v)

# ── AGND stitching tracks ─────────────────────────────────────────────────────
# R_bridge1.2 (12.51,49) <-> D_tvs_n1.2 (10.16,49)
track("AGND", pcbnew.F_Cu, 10.16, 49, 12.51, 49)
# R_bridge2.2 (12.51,57) <-> D_tvs_p1.2 (10.16,57)
track("AGND", pcbnew.F_Cu, 10.16, 57, 12.51, 57)
# R_bridge1.2 <-> R_bridge2.2 (vertical stitch)
track("AGND", pcbnew.F_Cu, 12.51, 49, 12.51, 57)
# Connect R_bridge1.2 toward zone (zone starts at Y=40, extend down to pad)
track("AGND", pcbnew.F_Cu,  8.0, 47, 12.51, 49)
track("AGND", pcbnew.F_Cu,  8.0, 47,  8.0,  40)

# U10 ADS8866 AGND pads: pad3(54.85,53), pad5(54.85,54), pad6(59.15,54)
track("AGND", pcbnew.F_Cu, 54.85, 53, 54.85, 54)
track("AGND", pcbnew.F_Cu, 54.85, 54, 59.15, 54)
# C_flt4.2 (50.48,58) <-> U10.5 (54.85,54)
track("AGND", pcbnew.F_Cu, 50.48, 58, 54.85, 58)
track("AGND", pcbnew.F_Cu, 54.85, 58, 54.85, 54)

# ── DGND stitching ────────────────────────────────────────────────────────────
# U4.25 (64,13) needs via to reach B.Cu DGND zone
via("DGND", 64.0, 13.0)
# U_temp1 pad1 (67,43) - through-hole, needs B.Cu zone connection
# Add a track on B.Cu from pad toward zone
track("DGND", pcbnew.B_Cu, 67.0, 43.0, 65.0, 43.0)
track("DGND", pcbnew.B_Cu, 65.0, 43.0, 65.0, 40.0)
# Bridge the two disconnected F.Cu tracks near Teensy bypass (71.13,48.18) and (66.48,47.51)
track("DGND", pcbnew.F_Cu, 66.48, 47.51, 71.13, 48.18)
# C_byp_100n1.2 (74.48,48) to via at (71.96,48.18)
track("DGND", pcbnew.F_Cu, 74.48, 48.0, 71.96, 48.18)
# B.Cu track (79.16,24.61) to F.Cu track (74.48,32)
via("DGND", 74.48, 32.0)
track("DGND", pcbnew.B_Cu, 79.16, 24.61, 74.48, 24.61)
track("DGND", pcbnew.B_Cu, 74.48, 24.61, 74.48, 32.0)

board.Save(board.GetFileName())
pcbnew.Refresh()
print("Stitching tracks added. Press B to refill zones, then re-run DRC.")
