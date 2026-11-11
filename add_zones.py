import pcbnew
board = pcbnew.GetBoard()

def mm(v):
    return pcbnew.FromMM(v)

def add_zone(net_name, layer, x1, y1, x2, y2):
    net = board.FindNet(net_name)
    if net is None:
        print(f"Net not found: {net_name}")
        return
    zone = pcbnew.ZONE(board)
    zone.SetNet(net)
    zone.SetLayer(layer)
    zone.SetIsFilled(False)
    zone.SetMinThickness(mm(0.25))
    zone.SetThermalReliefGap(mm(0.5))
    outline = zone.Outline()
    outline.NewOutline()
    outline.Append(mm(x1), mm(y1))
    outline.Append(mm(x2), mm(y1))
    outline.Append(mm(x2), mm(y2))
    outline.Append(mm(x1), mm(y2))
    board.Add(zone)
    print(f"Added {net_name} zone on {layer}")

# AGND — analog section, front copper
add_zone("AGND", pcbnew.F_Cu, 0, 40, 65, 110)

# DGND — digital section, back copper
add_zone("DGND", pcbnew.B_Cu, 63, 40, 110, 110)

# GND (power section top strip) — front copper
add_zone("GND", pcbnew.F_Cu, 0, 0, 110, 42)

pcbnew.Refresh()
print("Zones added. Run DRC or use Edit -> Fill All Zones (B) to fill.")
