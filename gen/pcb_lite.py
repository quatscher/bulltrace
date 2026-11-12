r"""Leiterplatte der Testplatine BullTrace Lite (Ordner lite/). Mit dem Python von KiCad ausführen:

    KP="/c/Program Files/KiCad/10.0/bin/python.exe"
    "$KP" gen/pcb_lite.py place     # Platine, Footprints, Netze, Massefläche Innenlage 1
    "$KP" gen/pcb_lite.py stitch    # Massepads durchkontaktieren (vor dem Routing)
    "$KP" gen/pcb_lite.py route     # Freerouting, routet bei offenen Verbindungen nach
    "$KP" gen/pcb_lite.py clean     # Leiterbahnstummel entfernen (eigener Prozess)
    "$KP" gen/pcb_lite.py finish    # Kupferflächen, Bezeichner, Massefläche unten, füllen

Nutzt die Funktionen der Hauptplatine (pcb.py, post.py, route.py) mit eigenen Einstellungen.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kigen  # noqa: E402

kigen.PROJECT = "bulltrace_lite"
kigen.ROOT_UUID = kigen.uid("root", "bulltrace_lite")
import design_lite  # noqa: E402
import pcb  # noqa: E402
import post  # noqa: E402
import project_rules  # noqa: E402
import route  # noqa: E402
import zones  # noqa: E402

ROOT = os.path.dirname(HERE)
PROJECT_DIR = os.path.join(ROOT, "lite")
PCB = os.path.join(PROJECT_DIR, "bulltrace_lite.kicad_pcb")
OUT = os.path.join(ROOT, "build", "lite")
W, H = 90.0, 50.0
MM = pcbnew.FromMM
OX, OY = zones.ORIGIN

# Einstellungen der gemeinsamen Module auf diese Platine umstellen
zones.BOARD_W, zones.BOARD_H, zones.ANALOG = W, H, []
post.PCB = route.PCB = PCB
route.OUT = OUT
post.GND = ("GND",)
post.WIDE = ()
post.TO_EP = []
post.POURS = [("+VBUS", ["J1", "C1", "U2"]), ("+VBAT", ["U2", "C2"])]
project_rules.PRO = os.path.join(PROJECT_DIR, "bulltrace_lite.kicad_pro")
project_rules.HIGH = []
project_rules.MEDIUM = ["+VBUS", "+VBAT", "BAT_RAW"]
# +3V3 nur 0,3 mm: geht an viele kleine Pads; der ESP32 zieht kurzzeitig ca. 0,35 A (ca. 25 mV Abfall)
project_rules.POWER = ["+3V3", "+3V0_A", "EXC1", "EXC2", "GND"]

S = {"R0402": (1.91, 0.99), "C0402": (1.87, 0.97), "0603": (3.01, 1.51), "R0805": (3.41, 1.95),
     "C0805": (3.45, 2.01), "SOT23": (3.91, 3.45), "TP": (2.55, 2.55)}
P = {}


def at(ref, x, y, rot=0):
    assert ref not in P, ref
    P[ref] = (x, y, rot, "F")


def pack(x0, y0, x1, items, gap=0.5):
    x, y, rowh = x0, y0, 0.0
    for ref, key in items:
        w, h = S[key]
        if x + w > x1 + 1e-6 and x > x0:
            x, y, rowh = x0, y + rowh + gap, 0.0
        at(ref, round(x + w / 2, 3), round(y + h / 2, 3))
        x += w + gap
        rowh = max(rowh, h)
    return y + rowh


def placement():
    # Versorgung links
    at("J1", 4.4, 14.0, 270)
    at("U1", 14.5, 14.0)
    pack(10.6, 8.6, 15.5, [("R1", "R0402"), ("R2", "R0402")])
    at("U2", 22.5, 12.5)
    pack(10.5, 2.8, 30.0, [("C1", "C0805"), ("R3", "R0402"), ("R4", "R0402"), ("D1", "0603"), ("R5", "R0402"), ("D2", "0603"), ("C2", "C0805")])
    at("J2", 6.5, 30.0, 270)
    at("Q1", 15.5, 30.0)
    at("SW1", 14.0, 44.5)
    at("U3", 33.0, 9.0)
    pack(36.5, 6.0, 47.5, [("C3", "C0805"), ("C4", "0603"), ("C5", "C0805"), ("C6", "0603")])
    at("U4", 33.0, 17.5)
    pack(36.5, 15.5, 47.5, [("C7", "0603"), ("C8", "0603"), ("R6", "R0402"), ("R7", "R0402"), ("C9", "C0402"), ("R8", "R0402"), ("R9", "R0402")])
    # ESP32 rechts, Antenne zeigt nach rechts ueber den kupferfreien Rand
    at("U5", 76.5, 25.0, 270)
    at("SW2", 52.0, 5.0)
    at("SW3", 62.0, 5.0)
    at("SW4", 72.0, 5.0)
    pack(68.0, 9.2, 84.0, [("R10", "R0402"), ("C12", "0603"), ("R11", "R0402"), ("R12", "R0402")])
    pack(68.0, 11.6, 84.0, [("C11", "C0402"), ("C10", "C0805")])
    pack(64.0, 36.5, 89.0, [("R13", "R0402"), ("D3", "0603"), ("R14", "R0402"), ("D4", "0603")])
    # Wandler in der Mitte: Analogpins links, Digitalpins rechts zum ESP32
    at("U6", 56.0, 28.0)
    pack(52.6, 19.4, 63.0, [("C60", "0603"), ("C62", "C0402"), ("C61", "0603"), ("R60", "R0402"), ("R61", "R0402"),
                            ("R62", "R0402"), ("R63", "R0402"), ("R64", "R0402"), ("R65", "R0402"), ("R66", "R0402")])
    # Brueckenkanaele links vom Wandler, Streifenanschluesse an der Unterkante
    for n, y0 in ((1, 20.5), (2, 29.0)):
        k = n + 1
        pack(23.0, y0, 51.2, [("R%d5" % k, "0603"), ("C%d0" % k, "C0805"), ("R%d0" % k, "R0805"), ("R%d1" % k, "R0805"),
                              ("R%d2" % k, "R0805"), ("Q%d" % k, "SOT23"), ("D%d" % (4 + n), "SOT23"),
                              ("R%d3" % k, "0603"), ("R%d4" % k, "R0402"), ("R%d6" % k, "0603"), ("R7%d" % n, "0603"), ("R%d7" % k, "0603"),
                              ("C%d1" % k, "0603"), ("C%d2" % k, "C0402"), ("C%d3" % k, "C0402"), ("R%d8" % k, "0603"),
                              ("R%d9" % k, "0603"), ("C%d4" % k, "C0402")])
    at("J3", 31.0, 43.6)
    at("J4", 45.0, 43.6)
    pack(63.0, 41.5, 83.0, [("TP%d" % i, "TP") for i in range(1, 7)])


def antenna_keepout(board):
    # Antennenbereich des ESP32-Moduls: kein Kupfer auf allen Lagen
    ka = pcbnew.ZONE(board)
    ka.SetIsRuleArea(True)
    ka.SetDoNotAllowZoneFills(True)
    ka.SetDoNotAllowTracks(True)
    ka.SetDoNotAllowVias(True)
    ka.SetDoNotAllowPads(False)
    ka.SetDoNotAllowFootprints(False)
    ka.SetLayerSet(pcbnew.LSET.AllCuMask())
    ka.SetZoneName("Antenne")
    ol = ka.Outline()
    ol.NewOutline()
    for x, y in ((82.8, 15.5), (90, 15.5), (90, 34.5), (82.8, 34.5)):
        ol.Append(MM(OX + x), MM(OY + y))
    board.Add(ka)


def place():
    placement()
    pcb.PROJECT_DIR = PROJECT_DIR
    pcb.design = design_lite
    board, d, nets, missing = pcb.build(P, outline=(W, H), holes=[(4, 4), (4, H - 4), (57, H - 4)])
    if missing:
        print("NICHT PLATZIERT:", " ".join(missing))
    zones._zone(board, nets["GND"], pcbnew.In1_Cu, zones.BOARD, 0, "GND_In1")
    board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
    for f in board.GetFootprints():
        t = f.Reference()
        t.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8)))
        t.SetTextThickness(MM(0.1))
    pcbnew.SaveBoard(PCB, board)
    project_rules.main()


def usb_hand_tracks(board):
    """USB-Datenleitungen an der Buchse von Hand: die doppelten Pins (A6/B6 = D+, A7/B7 = D-) liegen
    verschachtelt, der Autorouter erzeugt dort Kurzschluesse. D- von A7 laeuft ueber zwei kleine
    Durchkontaktierungen auf der Unterseite um D+ herum."""
    T = pcbnew.ToMM

    def pad(ref, num):
        p = [q for q in board.FindFootprintByReference(ref).Pads() if q.GetNumber() == num][0]
        return T(p.GetPosition().x), T(p.GetPosition().y), p.GetNet()

    def track(x1, y1, x2, y2, net, layer=pcbnew.F_Cu, w=0.2):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(MM(x1), MM(y1)))
        t.SetEnd(pcbnew.VECTOR2I(MM(x2), MM(y2)))
        t.SetWidth(MM(w))
        t.SetLayer(layer)
        t.SetNet(net)
        board.Add(t)

    def via(x, y, net):
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        v.SetWidth(pcbnew.F_Cu, MM(0.45))
        v.SetDrill(MM(0.2))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(net)
        board.Add(v)

    a6x, a6y, dp = pad("J1", "A6")
    b6x, b6y, _ = pad("J1", "B6")
    a7x, a7y, dn = pad("J1", "A7")
    b7x, b7y, _ = pad("J1", "B7")
    p1x, p1y, _ = pad("U1", "1")     # D-
    p3x, p3y, _ = pad("U1", "3")     # D+
    p2x, p2y, gnd = pad("U1", "2")
    xj, xv = a6x + 2.15, a6x + 1.45
    # D+: beide Pins nach rechts, rechts der Buchse verbinden, weiter zu U1 Pin 3
    track(a6x, a6y, xj, a6y, dp)
    track(b6x, b6y, xj, b6y, dp)
    track(xj, a6y, xj, b6y, dp)
    track(xj, b6y, p3x - 0.9, p3y, dp)
    track(p3x - 0.9, p3y, p3x, p3y, dp)
    # D-: B7 direkt zu U1 Pin 1; A7 ueber die Unterseite dazu
    track(b7x, b7y, p1x - 0.9, b7y, dn)
    track(p1x - 0.9, b7y, p1x, p1y, dn)
    track(a7x, a7y, xv, a7y, dn)
    via(xv, a7y, dn)
    track(xv, a7y, xv, b7y - 0.85, dn, pcbnew.B_Cu)
    track(xv, b7y - 0.85, xv + 1.3, b7y - 0.85, dn, pcbnew.B_Cu)
    via(xv + 1.3, b7y - 0.85, dn)
    track(xv + 1.3, b7y - 0.85, xv + 1.3, b7y, dn)


def main():
    step = sys.argv[1]
    if step == "place":
        place()
    elif step == "stitch":
        board = pcbnew.LoadBoard(PCB)
        post.stitch(board)
        usb_hand_tracks(board)
        zones.fill(board)
        pcbnew.SaveBoard(PCB, board)
        project_rules.main()
    elif step == "route":
        sys.argv = [sys.argv[0]] + sys.argv[2:]
        route.main()
    elif step == "values":
        # Werte aus dem Entwurf in die fertige Platine uebernehmen (wenn sich nur ein Bauteilwert geaendert hat)
        board = pcbnew.LoadBoard(PCB)
        d = design_lite.build()
        for f in board.GetFootprints():
            ref = f.GetReference()
            if ref in d.refs and f.GetValue() != d.refs[ref][1].value:
                print(ref, f.GetValue(), "->", d.refs[ref][1].value)
                f.SetValue(d.refs[ref][1].value)
        pcbnew.SaveBoard(PCB, board)
        project_rules.main()
    elif step == "clean":
        board = pcbnew.LoadBoard(PCB)
        post.remove_dangling(board)
        pcbnew.SaveBoard(PCB, board)
        project_rules.main()
    elif step == "finish":
        board = pcbnew.LoadBoard(PCB)
        antenna_keepout(board)     # erst nach dem Routing: Freerouting haengt sonst beim Einlesen
        post.add_pours(board)
        post.place_refs(board)
        zones._zone(board, board.FindNet("GND"), pcbnew.B_Cu, zones.BOARD, 0, "GND_B")
        for name, nodes in kigen.read_kicad_netlist(os.path.join(OUT, "netlist.net")).items():
            if name.startswith("unconnected-"):
                ni = pcbnew.NETINFO_ITEM(board, name)
                board.Add(ni)
                for node in nodes:
                    ref, pin = node.split(".", 1)
                    for p in board.FindFootprintByReference(ref).Pads():
                        if p.GetNumber() == pin and p.GetNetname() == "":
                            p.SetNet(ni)
        zones.fill(board)
        pcbnew.SaveBoard(PCB, board)
        project_rules.main()


if __name__ == "__main__":
    main()
