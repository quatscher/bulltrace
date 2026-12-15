r"""Leiterplatte von BullTrace Lite (Ordner lite/). Mit dem Python von KiCad ausführen:

    KP="/c/Program Files/KiCad/10.0/bin/python.exe"
    "$KP" gen/pcb_lite.py place     # Platine, Footprints, Netze, Massefläche Innenlage 1
    "$KP" gen/pcb_lite.py stitch    # Massepads durchkontaktieren (vor dem Routing)
    "$KP" gen/pcb_lite.py route     # Freerouting, routet bei offenen Verbindungen nach
    "$KP" gen/pcb_lite.py clean     # Leiterbahnstummel entfernen (eigener Prozess)
    "$KP" gen/pcb_lite.py finish    # Kupferflächen, Bezeichner, Massefläche unten, füllen

Weitere Schritte: values (geänderte Bauteilwerte in die fertige Platine übernehmen), labels (nur den
Bestückungsdruck erneuern), holes (Bohrungen auf 0,3 mm), sizes (Abmessungen der Footprints ausgeben).

Alles, was diese Platine ausmacht, steht hier: Maße, Platzierung, Netzklassen, Kupferflächen, Beschriftung.
Die Hilfsmodule pcb.py, post.py, route.py, zones.py und project_rules.py bekommen von hier ihre Einstellungen.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design_lite  # noqa: E402
import kigen  # noqa: E402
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

# Umriss der Masseflächen (Innenlage 1 und Unterseite). Er ist mit 120 x 80 mm größer als die Platine; gefüllt
# wird nur innerhalb des Platinenumrisses. So sind die gebauten Platinen (r2) entstanden, deshalb bleibt es dabei.
GND_OUTLINE = [(0, 0), (120.0, 0), (120.0, 80.0), (0, 80.0)]

# Einstellungen der Hilfsmodule
zones.BOARD_W, zones.BOARD_H = W, H
route.PCB, route.OUT = PCB, OUT
post.POURS = [("+VBUS", ["J1", "C1", "U2"]), ("+VBAT", ["U2", "C2"])]
project_rules.PRO = os.path.join(PROJECT_DIR, "bulltrace_lite.kicad_pro")
project_rules.MEDIUM = ["+VBUS", "+VBAT", "BAT_RAW"]
# +3V3 nur 0,3 mm: geht an viele kleine Pads; der ESP32 zieht kurzzeitig ca. 0,35 A (ca. 25 mV Abfall)
project_rules.POWER = ["+3V3", "+3V0_A", "EXC1", "EXC2", "GND"]
# Die USB-Buchse sitzt buendig an der Kante, ihr Bestueckungsdruck wird dort abgeschnitten: unkritisch
# Die Waermebohrungen von U2 und U5 sind gegenueber der Bibliothek auf 0,3 mm vergroessert (holes_standard)
project_rules.SEVERITIES = {"silk_edge_clearance": "ignore", "lib_footprint_mismatch": "ignore"}

S = {"R0402": (1.91, 0.99), "C0402": (1.87, 0.97), "0603": (3.01, 1.51), "R0805": (3.41, 1.95),
     "C0805": (3.45, 2.01), "SOT23": (3.91, 3.45), "TP": (2.55, 2.55)}
SOT235 = (3.91, 3.45)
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
    # USB-Buchse buendig mit der Platinenkante (Gehaeusevorderkante bei x = 0), sonst stoesst der Stecker an
    at("J1", 3.65, 14.0, 270)
    at("U1", 14.5, 14.0)
    pack(10.6, 8.6, 15.5, [("R1", "R0402"), ("R2", "R0402")])
    at("U2", 22.5, 12.5)
    pack(10.5, 2.8, 30.0, [("C1", "C0805"), ("R3", "R0402"), ("R4", "R0402"), ("D1", "0603"), ("R5", "R0402"), ("D2", "0603"), ("C2", "C0805")])
    at("J2", 6.5, 30.0, 270)
    at("Q1", 15.5, 30.0)
    at("SW1", 14.0, 44.5)
    at("U3", 33.0, 9.0)
    # Regler: Eingangskondensator links am Eingangspin (1), Ausgangskondensator rechts am Ausgangspin (5)
    at("C4", 29.3, 8.1, 180)
    pack(36.5, 6.0, 47.5, [("C6", "0603"), ("C5", "C0805"), ("C3", "C0805")])
    at("U4", 33.0, 17.5)
    at("C7", 29.3, 16.6, 180)
    at("C8", 36.8, 16.4)
    pack(38.9, 15.5, 47.5, [("R6", "R0402"), ("R7", "R0402"), ("C9", "C0402"), ("R8", "R0402"), ("R9", "R0402")])
    # ESP32 rechts, Antenne zeigt nach rechts ueber den kupferfreien Rand
    at("U5", 76.5, 25.0, 270)
    at("SW2", 52.0, 5.0)
    at("SW3", 62.0, 5.0)
    at("SW4", 72.0, 5.0)
    pack(68.0, 9.2, 84.0, [("R10", "R0402"), ("C12", "0603"), ("R11", "R0402"), ("R12", "R0402")])
    # Stuetzkondensatoren direkt am Versorgungspin des Moduls (Pin 2, daneben Pin 1 = Masse)
    at("C10", 80.3, 13.6)
    at("C11", 80.3, 11.8)
    pack(76.3, 36.3, 82.8, [("R13", "R0402"), ("D3", "0603"), ("R14", "R0402"), ("D4", "0603")])
    # Wandler in der Mitte: Analogpins links, Digitalpins rechts zum ESP32
    at("U6", 56.0, 28.0)
    # Kondensatoren des Wandlers direkt an den Pins: C60 an AVDD (1), C61 an DVDD (20), C62 an CAP (18) / DGND (19)
    at("C60", 53.9, 23.3)
    at("C61", 58.1, 23.3, 180)
    at("C62", 60.7, 26.05, 90)
    # Taktwiderstand an der Quelle (ESP32 Pin 17), die uebrigen Digitalwiderstaende zwischen Wandler und ESP32
    at("R60", 62.0, 20.56, 180)
    at("R64", 62.0, 19.2, 180)
    at("R61", 61.6, 28.3)
    at("R62", 61.6, 31.6)
    at("R63", 61.6, 33.0)
    at("R65", 61.6, 34.4)
    at("R66", 61.6, 35.8)
    # Differenzkondensatoren direkt an den Eingangspins (3/4 und 5/6)
    at("C21", 51.0, 25.9, 270)
    at("C31", 51.0, 29.1, 90)
    # Brueckenkanaele links vom Wandler, Streifenanschluesse an der Unterkante
    for n, y0 in ((1, 20.5), (2, 29.0)):
        k = n + 1
        pack(23.0, y0, 49.4, [("R%d5" % k, "0603"), ("C%d0" % k, "C0805"), ("R%d0" % k, "R0805"), ("R%d1" % k, "R0805"),
                              ("R%d2" % k, "R0805"), ("Q%d" % k, "SOT23"), ("D%d" % (4 + n), "SOT23"),
                              ("R%d3" % k, "0603"), ("R%d4" % k, "R0402"), ("R%d6" % k, "0603"), ("R7%d" % n, "0603"), ("R%d7" % k, "0603"),
                              ("C%d2" % k, "C0402"), ("C%d3" % k, "C0402")])
    # Teiler fuer die Brueckenspannung 1 unter dem Wandler, nahe an dessen Pin 7
    at("R28", 53.7, 33.0)
    at("R29", 56.9, 33.0)
    at("C24", 59.5, 33.0)
    # Ersatzlast an der Brueckenspannung 2 (gleicht den Messteiler an EXC1 aus)
    at("R38", 36.5, 36.2)
    at("R39", 39.6, 36.2)
    at("J3", 31.0, 43.6)
    at("J4", 45.0, 43.6)
    # Piezofolie: Stecker rechts neben den Streifensteckern, Ladungsverstaerker unter dem Wandler (Pins 9/10)
    at("J5", 70.0, 43.6)
    at("C83", 51.0, 32.2, 90)      # direkt an den Eingangspins 9/10
    at("R84", 53.0, 34.7)
    at("U7", 55.6, 37.3)
    at("C81", 58.75, 36.4)          # Stuetzkondensator an Pin 5
    at("R80", 58.75, 38.2)
    at("D7", 61.8, 38.9)
    at("R85", 66.0, 37.6, 180)
    at("C80", 55.6, 40.6, 180)     # Rueckkopplung: Kondensator und Entladewiderstand direkt am Verstaerker
    at("R81", 60.4, 41.7)
    at("TP7", 50.6, 35.5)
    at("C82", 51.5, 37.65, 180)
    at("R82", 51.7, 39.0)
    at("R83", 51.7, 40.1)
    # Messpunkte nahe an ihrem Netz (keine langen Stichleitungen quer ueber die Platine)
    pack(77.0, 41.5, 83.0, [("TP1", "TP"), ("TP2", "TP")])
    at("TP3", 26.3, 18.2)
    at("TP4", 20.8, 22.0)
    at("TP5", 20.8, 33.5)
    at("TP6", 21.5, 45.0)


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
    for x, y in ((83.0, 0), (90, 0), (90, 50), (83.0, 50)):
        ol.Append(MM(OX + x), MM(OY + y))
    board.Add(ka)


def silk_labels(board):
    """Beschriftung im Bestueckungsdruck: Akkupolung, Kanaele, Taster, Schalter, Messpunkte. Liefert die belegten Flaechen."""
    T = pcbnew.ToMM
    boxes = []

    def text(s, x, y, h=1.0):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(MM(h), MM(h)))
        t.SetTextThickness(MM(0.15))
        t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        board.Add(t)
        w = 0.9 * h * len(s) + 0.3
        boxes.append((x - w / 2, y - h / 2 - 0.2, x + w / 2, y + h / 2 + 0.2))

    def fp(ref):
        f = board.FindFootprintByReference(ref)
        bb = f.GetBoundingBox(False)
        pads = {p.GetNumber(): (T(p.GetPosition().x), T(p.GetPosition().y)) for p in f.Pads()}
        return (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom())), pads

    b, pads = fp("J2")
    text("+", b[2] + 1.0, pads["1"][1], 1.4)      # Pin 1 = Akku plus
    text("-", b[2] + 1.0, pads["2"][1], 1.4)
    text("AKKU", (b[0] + b[2]) / 2, b[1] - 1.0)
    for ref, s in (("J3", "KANAL 1"), ("J4", "KANAL 2"), ("J5", "PIEZO")):
        b, pads = fp(ref)
        text(s, (b[0] + b[2]) / 2, b[1] - 1.0)
    for ref, s in (("SW2", "BOOT"), ("SW3", "RESET"), ("SW4", "START")):
        b, pads = fp(ref)
        text(s, (b[0] + b[2]) / 2, b[3] + 0.65, 0.8)
    b, pads = fp("SW1")                             # Schieber Richtung Pin 1 (+VBAT) = ein
    on_left = pads["1"][0] < pads["3"][0]
    y = b[1] - 0.9
    text("EIN", b[0] + 1.6 if on_left else b[2] - 1.6, y)
    text("AUS", b[2] - 1.6 if on_left else b[0] + 1.6, y)
    for ref, s in (("TP1", "GND"), ("TP2", "3V3"), ("TP3", "3V0"), ("TP4", "EXC1"), ("TP5", "EXC2"), ("TP6", "BAT")):
        b, pads = fp(ref)
        text(s, (b[0] + b[2]) / 2, b[1] - 0.8, 0.8)
    b, pads = fp("TP7")                             # ueber TP7 sitzt C83: Beschriftung links daneben
    text("PZ", b[0] - 1.1, (b[1] + b[3]) / 2, 0.8)
    text("BullTrace Lite r2", OX + 28.0, OY + 1.4, 1.2)
    return boxes


def place():
    placement()
    board, d, nets, missing = pcb.build(design_lite, P, outline=(W, H), holes=[(4, 4), (4, H - 4), (57, H - 4)])
    if missing:
        print("NICHT PLATZIERT:", " ".join(missing))
    zones._zone(board, nets["GND"], pcbnew.In1_Cu, GND_OUTLINE, 0, "GND_In1")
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
        v.SetWidth(pcbnew.F_Cu, MM(0.5))
        v.SetDrill(MM(0.3))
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


def holes_standard(board):
    """Kleinste Bohrung 0,3 mm: darunter berechnet JLCPCB einen Aufpreis (0,2 mm: rund 37 $ je Auftrag).
    Betrifft die Waermedurchkontaktierungen in den Footprints von U2 und U5 (Bibliothek: 0,2 mm)."""
    n = 0
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA" and pcbnew.ToMM(t.GetDrill()) < 0.3:
            t.SetDrill(MM(0.3))
            t.SetWidth(pcbnew.F_Cu, MM(0.5))
            n += 1
    for f in board.GetFootprints():
        for p in f.Pads():
            if 0 < pcbnew.ToMM(p.GetDrillSize().x) < 0.3:
                p.SetDrillSize(pcbnew.VECTOR2I(MM(0.3), MM(0.3)))
                n += 1
    print("Bohrungen auf 0,3 mm:", n)


def main():
    step = sys.argv[1]
    if step == "place":
        place()
    elif step == "sizes":
        pcb.sizes(design_lite)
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
    elif step == "unlabel":
        board = pcbnew.LoadBoard(PCB)
        for d in list(board.GetDrawings()):
            if isinstance(d, pcbnew.PCB_TEXT) and d.GetLayer() == pcbnew.F_SilkS:
                board.Remove(d)
        pcbnew.SaveBoard(PCB, board)
    elif step == "labels":
        # nur Beschriftung und Bezeichner neu setzen (Platine ist schon fertig verdrahtet);
        # das Entfernen der alten Beschriftung laeuft in einem eigenen Prozess
        import subprocess
        subprocess.run([sys.executable, os.path.abspath(__file__), "unlabel"], check=True)
        board = pcbnew.LoadBoard(PCB)
        post.place_refs(board, silk_labels(board))
        pcbnew.SaveBoard(PCB, board)
        project_rules.main()
    elif step == "holes":
        board = pcbnew.LoadBoard(PCB)
        holes_standard(board)
        zones.fill(board)
        pcbnew.SaveBoard(PCB, board)
        project_rules.main()
    elif step == "clean":
        board = pcbnew.LoadBoard(PCB)
        post.remove_dangling(board)
        pcbnew.SaveBoard(PCB, board)
        project_rules.main()
    elif step == "finish":
        board = pcbnew.LoadBoard(PCB)
        holes_standard(board)
        antenna_keepout(board)     # erst nach dem Routing: Freerouting haengt sonst beim Einlesen
        post.add_pours(board)
        post.place_refs(board, silk_labels(board))
        zones._zone(board, board.FindNet("GND"), pcbnew.B_Cu, GND_OUTLINE, 0, "GND_B")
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
