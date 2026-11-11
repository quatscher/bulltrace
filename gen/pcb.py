"""Erzeugt die Leiterplatte aus gen/design.py + gen/placement.py.

Aufruf (mit dem Python von KiCad!):
    "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" gen/pcb.py [sizes]

Schritte: leere 4-Lagen-Platine, Umriss, Footprints laden, Netze zuweisen,
platzieren, Masse-/Versorgungsflächen anlegen. Geroutet wird in route.py.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design  # noqa: E402
import kigen  # noqa: E402

PROJECT_DIR = os.path.join(os.path.dirname(HERE), "pressure_trace")
PCB = os.path.join(PROJECT_DIR, "pressure_trace.kicad_pcb")
MM = pcbnew.FromMM


def vec(x, y):
    return pcbnew.VECTOR2I(MM(x), MM(y))


def load_fp(fp):
    lib, name = fp.split(":")
    path = os.path.join(PROJECT_DIR, ".pretty") if lib == "pressure_trace" else os.path.join(kigen.FPDIR, lib + ".pretty")
    f = pcbnew.FootprintLoad(path, name)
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


def build(placement, outline=(120.0, 80.0), origin=(100.0, 60.0), holes=None):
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


def sizes():
    d = design.build()
    seen = {}
    for ref, (sheet, part) in sorted(d.refs.items()):
        if ref.startswith("#") or part.fp in seen:
            continue
        f = load_fp(part.fp)
        seen[part.fp] = courtyard_size(f)
    for fp, (w, h, cx, cy) in sorted(seen.items()):
        print("%-78s %6.2f x %6.2f  Mitte (%5.2f, %5.2f)" % (fp, w, h, cx, cy))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "sizes":
        sizes()
    else:
        import placement
        board, d, nets, missing = build(placement.PLACEMENT)
        if missing:
            print("NICHT PLATZIERT:", " ".join(missing))
        import zones
        zones.add(board, nets, tags=("In1",))
        board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
        for f in board.GetFootprints():
            t = f.Reference()
            t.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8)))
            t.SetTextThickness(MM(0.1))
        pcbnew.SaveBoard(PCB, board)
        import project_rules
        project_rules.main()   # SaveBoard schreibt die Projektdatei neu, Regeln danach setzen
        print("gespeichert:", PCB)
