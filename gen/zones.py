"""Kupferflächen der Leiterplatte: anlegen und füllen. Maße und Umrisse setzt das Platinenskript (pcb_lite.py)."""
import pcbnew

MM = pcbnew.FromMM
ORIGIN = (100.0, 60.0)      # Lage der linken oberen Platinenecke auf dem KiCad-Blatt (mm)
BOARD_W = BOARD_H = 0.0     # Platinenmaße in mm, setzt das Platinenskript


def _zone(board, net, layer, pts, prio, name):
    z = pcbnew.ZONE(board)
    z.SetNet(net)
    z.SetLayer(layer)
    z.SetAssignedPriority(prio)
    z.SetZoneName(name)
    z.SetLocalClearance(MM(0.25))
    z.SetMinThickness(MM(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(MM(0.25))
    z.SetThermalReliefSpokeWidth(MM(0.4))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(MM(ORIGIN[0] + x), MM(ORIGIN[1] + y))
    board.Add(z)
    return z


def fill(board):
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
