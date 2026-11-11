"""Masseflächen: Innenlage 1 und Unterseite, getrennt in AGND (Analogbereich) und DGND (Rest)."""
import pcbnew

from placement import BOARD_H, BOARD_W

MM = pcbnew.FromMM
ORIGIN = (100.0, 60.0)

# Analogbereich (Platinenkoordinaten): LDOs + Referenz in der Mitte, Messkette unten links
ANALOG = [(0, 42), (30, 42), (30, 27.6), (67.2, 27.6), (67.2, 40.4), (92.2, 40.4), (92.2, 47.6),
          (70.6, 47.6), (70.6, 59.2), (53, 59.2), (53, 80), (0, 80)]
BOARD = [(0, 0), (BOARD_W, 0), (BOARD_W, BOARD_H), (0, BOARD_H)]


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


LAYERS = {"In1": pcbnew.In1_Cu, "B": pcbnew.B_Cu}


def add(board, nets, tags=("In1", "B")):
    for tag in tags:
        layer = LAYERS[tag]
        _zone(board, nets["DGND"], layer, BOARD, 0, "DGND_" + tag)
        _zone(board, nets["AGND"], layer, ANALOG, 1, "AGND_" + tag)


def fill(board):
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
