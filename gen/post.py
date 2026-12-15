"""Arbeitsschritte an der Leiterplatte vor und nach dem Autorouting; aufgerufen von pcb_lite.py.

- stitch: jedes SMD-Massepad bekommt eine Durchkontaktierung zur Massefläche (vor dem Routing)
- add_pours: Kupferflächen für stromführende Netze
- remove_dangling: Leiterbahnstummel entfernen
- place_refs: Bauteilbezeichner im Bestückungsdruck setzen

Netze und Flächen setzt das Platinenskript.
"""
import math

import pcbnew

import zones

MM, TOMM = pcbnew.FromMM, pcbnew.ToMM
OX, OY = zones.ORIGIN

GND = ("GND",)      # Massenetze, deren SMD-Pads durchkontaktiert werden
WIDE = ()           # Netze mit breiten Bahnen: an ihren Pads bleibt mehr Abstand
POURS = []          # (Netz, Bauteile, deren Pads dieses Netzes die Fläche aufspannen)

VIA_D, VIA_DRILL, CLR, STUB_W = 0.6, 0.3, 0.2, 0.3
STUB_CLR = 0.16   # Abstand der Stichleitung zu fremdem Kupfer (Regel: 0,15 mm)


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
    ob = Obstacles(board)
    w, h = zones.BOARD_W, zones.BOARD_H
    added, failed = 0, []
    dirs = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 360, 15)]
    for f in board.GetFootprints():
        for p in f.Pads():
            net = p.GetNetname()
            if net not in GND or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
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

