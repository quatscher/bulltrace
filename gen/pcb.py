"""Baut die Leiterplatte aus einer Entwurfsbeschreibung (design_lite.py) und einer Platzierung.

Schritte: leere 4-Lagen-Platine, Umriss, Footprints laden, Netze zuweisen, platzieren, Befestigungslöcher.
Aufgerufen von pcb_lite.py (mit dem Python von KiCad); Flächen, Routing und Nacharbeit folgen dort.
"""
import os

import pcbnew

import kigen

MM = pcbnew.FromMM


def vec(x, y):
    return pcbnew.VECTOR2I(MM(x), MM(y))


def load_fp(fp):
    lib, name = fp.split(":")
    f = pcbnew.FootprintLoad(os.path.join(kigen.FPDIR, lib + ".pretty"), name)
    if f is None:
        raise RuntimeError("Footprint nicht ladbar: " + fp)
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    return f


def courtyard_size(f):
    bb = None
    for g in f.GraphicalItems():
        if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            b = g.GetBoundingBox()
            if bb is None:
                bb = b
            else:
                bb.Merge(b)
    if bb is None:
        bb = f.GetBoundingBox(False)
    return pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()), pcbnew.ToMM(bb.GetCenter().x), pcbnew.ToMM(bb.GetCenter().y)


def build(design, placement, outline, origin=(100.0, 60.0), holes=None):
    """design: Modul mit build() (liefert kigen.Design); placement: Referenz -> (x, y, Drehung, Seite);
    outline: Breite und Höhe der Platine in mm."""
    d = design.build()
    d.compute_globals()
    board = pcbnew.CreateEmptyBoard()
    board.SetCopperLayerCount(4)
    ox, oy = origin
    w, h = outline

    # Umriss mit abgerundeten Ecken (r = 2 mm)
    r = 2.0
    def seg(x1, y1, x2, y2):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(vec(ox + x1, oy + y1)); s.SetEnd(vec(ox + x2, oy + y2))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)
    def arc(cx, cy, sx, sy):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetCenter(vec(ox + cx, oy + cy)); s.SetStart(vec(ox + sx, oy + sy))
        s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)
    seg(r, 0, w - r, 0); seg(w, r, w, h - r); seg(w - r, h, r, h); seg(0, h - r, 0, r)
    arc(r, r, 0, r); arc(w - r, r, w - r, 0); arc(w - r, h - r, w, h - r); arc(r, h - r, r, h)

    # Netze
    nets = {}
    netlist = d.netlist()
    for name in sorted(netlist):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni

    missing = []
    for ref, (sheet, part) in sorted(d.refs.items()):
        if ref.startswith("#") or not part.on_board:
            continue
        f = load_fp(part.fp)
        f.SetReference(ref)
        f.SetValue(part.value)
        f.SetPath(pcbnew.KIID_PATH("/%s/%s" % (sheet.uuid, kigen.uid(sheet.name, "sym", ref))))
        if part.dnp:
            f.SetDNP(True)      # Alternativbestueckung: Footprint vorhanden, wird nicht bestueckt
        board.Add(f)
        pinmap = d.resolve(part)
        for pad in f.Pads():
            net = pinmap.get(pad.GetNumber())
            if net:
                pad.SetNet(nets[net])
        if ref in placement:
            x, y, rot, side = placement[ref]
            if side == "B":
                f.SetLayerAndFlip(pcbnew.B_Cu)
            f.SetOrientationDegrees(rot)
            f.SetPosition(vec(ox + x, oy + y))
        else:
            missing.append(ref)
            f.SetPosition(vec(ox + w + 20 + (len(missing) % 12) * 12, oy + (len(missing) // 12) * 12))

    # Befestigungsloecher M3
    for i, (hx, hy) in enumerate(holes or [(4, 4), (w - 4, 4), (4, h - 4), (w - 4, h - 4)]):
        f = load_fp("MountingHole:MountingHole_3.2mm_M3")
        f.SetReference("H%d" % (i + 1)); f.SetValue("M3")
        f.Reference().SetVisible(False)
        f.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        f.SetPosition(vec(ox + hx, oy + hy))
        board.Add(f)
    return board, d, nets, missing


def sizes(design):
    """Hilfe beim Platzieren: Abmessungen der Bauteilflächen (Courtyard) aller verwendeten Footprints."""
    d = design.build()
    seen = {}
    for ref, (sheet, part) in sorted(d.refs.items()):
        if ref.startswith("#") or part.fp in seen:
            continue
        f = load_fp(part.fp)
        seen[part.fp] = courtyard_size(f)
    for fp, (w, h, cx, cy) in sorted(seen.items()):
        print("%-78s %6.2f x %6.2f  Mitte (%5.2f, %5.2f)" % (fp, w, h, cx, cy))

