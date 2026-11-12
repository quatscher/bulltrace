"""Nacharbeit nach dem Autorouting:

1. Kupferflächen für die stromführenden Netze der Wandler und Regler (breite, kurze Verbindungen)
2. Durchkontaktierung jedes SMD-Massepads zur Massefläche (Innenlage 1)
3. Masseflächen auf der Unterseite, alle Flächen füllen

    "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" gen/post.py
"""
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zones  # noqa: E402

ROOT = os.path.dirname(HERE)
PCB = os.path.join(ROOT, "pressure_trace", "pressure_trace.kicad_pcb")
MM, TOMM = pcbnew.FromMM, pcbnew.ToMM
OX, OY = zones.ORIGIN

# (Netz, Bauteile deren Pads dieses Netzes die Fläche aufspannen)
POURS = [
    ("BST_SW", ["L1", "U2", "R7", "C6"]),
    ("+VSYS", ["L1", "C3", "C4", "U2"]),
    ("+5V_DIG", ["U2", "C8", "C9", "C10", "C12"]),
    ("+5V_DIG", ["U4", "C17"]),
    ("PN_INP", ["L2", "D3", "U4"]),
    ("+12V_RAW", ["D3", "C24", "C25"]),
    ("PN_OUTN", ["L3", "D4", "U4"]),
    ("-12V_RAW", ["D4", "C26", "C27"]),
    ("LDO_P_IN", ["FB1", "C28", "U5"]),
    ("+12V_CLEAN", ["U5", "C32"]),
    ("LDO_N_IN", ["FB2", "C29", "U6"]),
    ("-12V_CLEAN", ["U6", "C33"]),
    ("CHG_VCC", ["R3", "C1", "U1"]),
    ("+VBAT", ["U1", "C2"]),
    ("+3V3", ["U3", "C14", "C15"]),
]

VIA_D, VIA_DRILL, CLR, STUB_W = 0.6, 0.3, 0.2, 0.3
STUB_CLR = 0.16   # Abstand der Stichleitung zu fremdem Kupfer (Regel: 0,15 mm)
# Massepins, die direkt unter dem Gehäuse an die Kühlfläche (Exposed Pad) desselben ICs gehen
TO_EP = [("U5", "8", "11"), ("U4", "9", "25"), ("U4", "11", "25"), ("U4", "2", "25"), ("U4", "3", "25"), ("U4", "19", "25")]
GND = ("AGND", "DGND")
WIDE = ("+VSYS", "+VBAT", "BAT_RAW")


def point_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def dist_poly_edge(x, y, poly):
    best = 1e9
    n = len(poly)
    for i in range(n):
        best = min(best, dist_seg(x, y, poly[i][0], poly[i][1], poly[(i + 1) % n][0], poly[(i + 1) % n][1]))
    return best


def dist_seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - x1 - t * dx, py - y1 - t * dy)


def dist_rect(px, py, r):
    x1, y1, x2, y2 = r
    dx = max(x1 - px, 0, px - x2)
    dy = max(y1 - py, 0, py - y2)
    return math.hypot(dx, dy)


class Obstacles:
    def __init__(self, board):
        self.rects = []   # (rect, netname)
        self.segs = []    # (x1, y1, x2, y2, halbe Breite, netname)
        self.circles = []  # (x, y, r, netname)
        for f in board.GetFootprints():
            for p in f.Pads():
                bb = p.GetBoundingBox()
                self.rects.append(((TOMM(bb.GetLeft()), TOMM(bb.GetTop()), TOMM(bb.GetRight()), TOMM(bb.GetBottom())),
                                   p.GetNetname()))
        for t in board.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T:
                self.circles.append((TOMM(t.GetPosition().x), TOMM(t.GetPosition().y), VIA_D / 2 + 0.1, t.GetNetname()))
            else:
                self.segs.append((TOMM(t.GetStart().x), TOMM(t.GetStart().y), TOMM(t.GetEnd().x), TOMM(t.GetEnd().y),
                                  TOMM(t.GetWidth()) / 2, t.GetNetname()))

    def free(self, x, y, radius, net, pad_margin_same=0.15):
        for r, n in self.rects:
            # an Pads breiter Stromnetze mehr Abstand lassen: dort kommt spaeter eine 1-mm-Bahn an
            need = radius + ((CLR + (0.45 if n in WIDE else 0.0)) if n != net else pad_margin_same)
            if dist_rect(x, y, r) < need:
                return False
        for x1, y1, x2, y2, hw, n in self.segs:
            if n != net and dist_seg(x, y, x1, y1, x2, y2) < radius + hw + CLR:
                return False
        for cx, cy, cr, n in self.circles:
            need = radius + cr + (CLR if n != net else 0.1)
            if math.hypot(x - cx, y - cy) < need:
                return False
        return True

    def stub_free(self, x1, y1, x2, y2, net, own_rect, STUB_W=STUB_W):
        CLR = STUB_CLR
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 0.1))
        for i in range(steps + 1):
            x = x1 + (x2 - x1) * i / steps
            y = y1 + (y2 - y1) * i / steps
            for r, n in self.rects:
                if n != net and dist_rect(x, y, r) < STUB_W / 2 + CLR:
                    return False
            for sx1, sy1, sx2, sy2, hw, n in self.segs:
                if n != net and dist_seg(x, y, sx1, sy1, sx2, sy2) < STUB_W / 2 + hw + CLR:
                    return False
            for cx, cy, cr, n in self.circles:
                if n != net and math.hypot(x - cx, y - cy) < STUB_W / 2 + cr + CLR:
                    return False
        return True


def add_pours(board):
    prio = 10
    for net, refs in POURS:
        xs, ys = [], []
        for ref in refs:
            f = board.FindFootprintByReference(ref)
            for p in f.Pads():
                if p.GetNetname() == net and p.IsOnLayer(pcbnew.F_Cu):
                    bb = p.GetBoundingBox()
                    xs += [TOMM(bb.GetLeft()), TOMM(bb.GetRight())]
                    ys += [TOMM(bb.GetTop()), TOMM(bb.GetBottom())]
        if not xs:
            print("  keine Pads für Fläche", net)
            continue
        m = 0.25
        z = pcbnew.ZONE(board)
        z.SetNet(board.FindNet(net))
        z.SetLayer(pcbnew.F_Cu)
        z.SetAssignedPriority(prio)
        prio += 1
        z.SetZoneName("PWR_" + net)
        z.SetLocalClearance(MM(0.2))
        z.SetMinThickness(MM(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in ((min(xs) - m, min(ys) - m), (max(xs) + m, min(ys) - m), (max(xs) + m, max(ys) + m), (min(xs) - m, max(ys) + m)):
            ol.Append(MM(x), MM(y))
        board.Add(z)


def _track(board, a, b, width, net):
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(a)
    tr.SetEnd(b)
    tr.SetWidth(MM(width))
    tr.SetLayer(pcbnew.F_Cu)
    tr.SetNet(net)
    board.Add(tr)


def stitch(board):
    skip = set()
    for ref, pin, ep in TO_EP:
        f = board.FindFootprintByReference(ref)
        a = [p for p in f.Pads() if p.GetNumber() == pin][0]
        dx = f.GetPosition().x - a.GetPosition().x
        dy = f.GetPosition().y - a.GetPosition().y
        if abs(dx) > abs(dy):
            end = pcbnew.VECTOR2I(a.GetPosition().x + (MM(0.9) if dx > 0 else -MM(0.9)), a.GetPosition().y)
        else:
            end = pcbnew.VECTOR2I(a.GetPosition().x, a.GetPosition().y + (MM(0.9) if dy > 0 else -MM(0.9)))
        _track(board, a.GetPosition(), end, 0.2, a.GetNet())   # gerade nach innen bis auf die Kühlfläche
        if ref != "U5":
            skip.add((ref, pin))
    ob = Obstacles(board)
    analog = [(OX + x, OY + y) for x, y in zones.ANALOG]
    w, h = zones.BOARD_W, zones.BOARD_H
    added, failed = 0, []
    dirs = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 360, 15)]
    for f in board.GetFootprints():
        for p in f.Pads():
            net = p.GetNetname()
            if net not in GND or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or (f.GetReference(), p.GetNumber()) in skip:
                continue
            px, py = TOMM(p.GetPosition().x), TOMM(p.GetPosition().y)
            bb = p.GetBoundingBox()
            own = (TOMM(bb.GetLeft()), TOMM(bb.GetTop()), TOMM(bb.GetRight()), TOMM(bb.GetBottom()))
            sw = max(0.15, min(STUB_W, own[2] - own[0], own[3] - own[1]))   # Stichleitung nie breiter als das Pad
            # schon eine Masse-Durchkontaktierung desselben Netzes direkt daneben?
            if any(n == net and math.hypot(px - cx, py - cy) < 1.2 for cx, cy, cr, n in ob.circles):
                continue
            done = False
            for dist in (0.9, 1.1, 1.3, 1.6, 2.0, 2.5, 3.0, 3.5):
                for dx, dy in dirs:
                    x, y = px + dx * dist, py + dy * dist
                    if not (OX + 0.8 < x < OX + w - 0.8 and OY + 0.8 < y < OY + h - 0.8):
                        continue
                    in_analog = point_in_poly(x, y, analog)
                    if in_analog != (net == "AGND") or dist_poly_edge(x, y, analog) < 0.8:
                        continue
                    if dist_rect(x, y, own) < VIA_D / 2 + 0.1:
                        continue
                    if not ob.free(x, y, VIA_D / 2, net):
                        continue
                    if not ob.stub_free(px, py, x, y, net, own, sw):
                        continue
                    via = pcbnew.PCB_VIA(board)
                    via.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
                    via.SetWidth(pcbnew.F_Cu, MM(VIA_D))
                    via.SetDrill(MM(VIA_DRILL))
                    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
                    via.SetNet(p.GetNet())
                    board.Add(via)
                    _track(board, p.GetPosition(), pcbnew.VECTOR2I(MM(x), MM(y)), sw, p.GetNet())
                    ob.circles.append((x, y, VIA_D / 2 + 0.1, net))
                    ob.segs.append((px, py, x, y, sw / 2, net))
                    added += 1
                    done = True
                    break
                if done:
                    break
            if not done:
                failed.append("%s.%s" % (f.GetReference(), p.GetNumber()))
    print("Masse-Durchkontaktierungen:", added, "| ohne Platz:", " ".join(failed) or "-")


def _pad(board, ref, num):
    return [p for p in board.FindFootprintByReference(ref).Pads() if p.GetNumber() == num][0]


def hand_tracks(board):
    """Verbindungen, die der Autorouter nicht verlässlich legt. Sie werden VOR dem Routing gesetzt,
    damit der Router sie respektiert und den Platz nicht anderweitig belegt."""
    # TPS61088: Pins 1 (VCC) und 10 (SS) an den Stirnseiten, Akku-Eingang Spule -> Eingangskondensator
    for ra, pa, rb, pb, width in (("C5", "1", "U2", "1", 0.2), ("U2", "10", "C7", "1", 0.2),
                                  ("U2", "13", "U2", "12", 0.2), ("L1", "1", "C3", "1", 1.0)):
        a, b = _pad(board, ra, pa), _pad(board, rb, pb)
        _track(board, a.GetPosition(), b.GetPosition(), width, a.GetNet())
    # VIN-Pin 9 (nur IC-Versorgung, kleiner Strom) an seinen Abblockkondensator C4, und C4 an C3
    vsys = board.FindNet("+VSYS")
    c4, c3, p9 = _pad(board, "C4", "1").GetPosition(), _pad(board, "C3", "1").GetPosition(), _pad(board, "U2", "9").GetPosition()
    def P(x, y):
        return pcbnew.VECTOR2I(MM(x), MM(y))
    xa = TOMM(p9.x) - 0.15
    for a, b, w in ((c4, P(xa, TOMM(c4.y) - 0.8), 0.25), (P(xa, TOMM(c4.y) - 0.8), P(xa, TOMM(p9.y) + 0.65), 0.25),
                    (P(xa, TOMM(p9.y) + 0.65), p9, 0.25),
                    (c3, P(TOMM(c3.x), TOMM(c3.y) + 1.6), 0.4), (P(TOMM(c3.x), TOMM(c3.y) + 1.6), P(TOMM(c4.x), TOMM(c3.y) + 1.6), 0.4),
                    (P(TOMM(c4.x), TOMM(c3.y) + 1.6), c4, 0.4)):
        _track(board, a, b, w, vsys)
    # Bootstrap-Kondensator C6 an Pin 8
    c6, p8 = _pad(board, "C6", "1").GetPosition(), _pad(board, "U2", "8").GetPosition()
    knee = P(TOMM(p8.x) - 0.75, TOMM(p8.y))
    _track(board, c6, knee, 0.2, _pad(board, "C6", "1").GetNet())
    _track(board, knee, p8, 0.2, _pad(board, "C6", "1").GetNet())
    # MODE/NC-Pins 12, 13 des TPS61088 an die benachbarte Masse-Durchkontaktierung
    p12 = _pad(board, "U2", "12")
    pos = p12.GetPosition()
    vias = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "DGND"]
    near = min(vias, key=lambda v: (v.GetPosition().x - pos.x) ** 2 + (v.GetPosition().y - pos.y) ** 2)
    _track(board, pos, near.GetPosition(), 0.2, p12.GetNet())
    # SET-Pin des LT3094 zum SET-Kondensator: schmale Bahn zwischen Masse-Durchkontaktierung und Pin 7
    setnet = board.FindNet("LDO_N_SET")
    pts = [(159.45, 94.675), (159.7, 94.76), (160.9, 94.76), (161.975, 94.775)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        _track(board, pcbnew.VECTOR2I(MM(x1), MM(y1)), pcbnew.VECTOR2I(MM(x2), MM(y2)), 0.15, setnet)


def remove_dangling(board):
    """Leiterbahnstummel entfernen, die der Autorouter bei Nachläufen gelegentlich stehen lässt."""
    removed = 0
    for _ in range(6):
        board.BuildConnectivity()
        conn = board.GetConnectivity()
        bad = [t for t in board.GetTracks()
               if t.Type() == pcbnew.PCB_TRACE_T and conn.TestTrackEndpointDangling(t, False)]
        if not bad:
            break
        for t in bad:
            board.Remove(t)
        removed += len(bad)
    print("entfernte Leiterbahnstummel:", removed)


def place_refs(board, reserved=()):
    """Bauteilbezeichner so setzen, dass sie weder Bauteile noch einander überdecken.

    Kandidaten: über, unter, rechts, links des Bauteils. Findet sich kein freier Platz,
    wird der Bezeichner im Bestückungsdruck ausgeblendet (er bleibt in den Fertigungsdaten).
    """
    def box(bb, grow=0.0):
        return (TOMM(bb.GetLeft()) - grow, TOMM(bb.GetTop()) - grow, TOMM(bb.GetRight()) + grow, TOMM(bb.GetBottom()) + grow)

    def hit(a, b):
        return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

    fps = list(board.GetFootprints())
    bodies = {f.GetReference(): box(f.GetBoundingBox(False), 0.05) for f in fps}
    w, h = zones.BOARD_W, zones.BOARD_H
    placed, hidden = list(reserved), 0
    # große Bauteile zuerst, dann der Reihe nach
    for f in sorted(fps, key=lambda f: -(bodies[f.GetReference()][2] - bodies[f.GetReference()][0])):
        ref = f.Reference()
        name = f.GetReference()
        if name.startswith("H"):
            continue
        ref.SetVisible(True)
        ref.SetTextAngleDegrees(0)
        ref.SetLayer(pcbnew.F_SilkS)
        b = bodies[name]
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        tw, th = 0.72 * len(name) + 0.2, 1.0
        cands = [(cx, b[1] - th / 2 - 0.15), (cx, b[3] + th / 2 + 0.15),
                 (b[2] + tw / 2 + 0.15, cy), (b[0] - tw / 2 - 0.15, cy)]
        ok = False
        for x, y in cands:
            t = (x - tw / 2, y - th / 2, x + tw / 2, y + th / 2)
            if t[0] < OX + 0.6 or t[1] < OY + 0.6 or t[2] > OX + w - 0.6 or t[3] > OY + h - 0.6:
                continue
            if any(hit(t, o) for n, o in bodies.items() if n != name) or any(hit(t, o) for o in placed):
                continue
            ref.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
            placed.append(t)
            ok = True
            break
        if not ok:
            ref.SetVisible(False)
            hidden += 1
    print("Bezeichner platziert:", len(placed) - len(reserved), "| ausgeblendet:", hidden)


def main():
    step = sys.argv[1] if len(sys.argv) > 1 else "finish"
    if step == "finish":
        # Stummel in einem eigenen Prozess entfernen: nach dem Loeschen von Bahnen liefert pcbnew
        # im selben Prozess ungueltige Objekte.
        import subprocess
        subprocess.run([sys.executable, os.path.abspath(__file__), "clean"], check=True)
    board = pcbnew.LoadBoard(PCB)
    if step == "clean":
        remove_dangling(board)
        pcbnew.SaveBoard(PCB, board)
        return
    if step == "stitch":
        stitch(board)
        hand_tracks(board)
    else:
        add_pours(board)
        place_refs(board)
        nets = {n: board.FindNet(n) for n in GND}
        zones.add(board, nets, tags=("B",))
        # Unbeschaltete Pins bekommen dieselben Platzhalter-Netze wie im Schaltplan (für den Schaltplan-Abgleich)
        import kigen
        for name, nodes in kigen.read_kicad_netlist(os.path.join(ROOT, "build", "netlist.net")).items():
            if not name.startswith("unconnected-"):
                continue
            ni = pcbnew.NETINFO_ITEM(board, name)
            board.Add(ni)
            for node in nodes:
                ref, pin = node.split(".", 1)
                for p in board.FindFootprintByReference(ref).Pads():
                    if p.GetNumber() == pin and p.GetNetname() == "":
                        p.SetNet(ni)
    zones.fill(board)
    pcbnew.SaveBoard(PCB, board)
    import project_rules
    project_rules.main()


if __name__ == "__main__":
    main()
