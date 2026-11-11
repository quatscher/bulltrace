"""Bauteilplatzierung (mm, Ursprung = linke obere Platinenecke, Platine 120 x 80).

Grobe Aufteilung:
  oben links   Laden / Akku / 5-V-Wandler / +-15-V-Wandler   (laut, DGND)
  oben rechts  ESP32, 3,3-V-Regler, Programmierstecker        (DGND)
  Mitte        +-12-V-LDOs, Referenz, Analog-Hilfsspannungen   (AGND)
  unten links  Sensorstecker, Eingangsschutz, INA849, Filter, ADC (AGND, weit weg von den Wandlern)
  rechts       Teensy 4.1, darunter Testpunkte
"""
BOARD_W, BOARD_H = 120.0, 80.0

# Courtyard-Größen (Breite, Höhe) bei 0 Grad
SIZE = {
    "R0402": (1.91, 0.99), "C0402": (1.87, 0.97), "0603": (3.01, 1.51), "R0805": (3.41, 1.95),
    "C0805": (3.45, 2.01), "1206": (4.65, 2.35), "TANT": (4.97, 3.35), "SOD123": (4.75, 2.35),
    "TP": (2.55, 2.55), "SOT23": (3.91, 3.45), "NT": (1.5, 0.5),
}

PLACEMENT = {}


def at(ref, x, y, rot=0, side="F"):
    if ref in PLACEMENT:
        raise ValueError("doppelt platziert: " + ref)
    PLACEMENT[ref] = (x, y, rot, side)


def pack(x0, y0, x1, items, gap=0.45):
    """Kleinteile zeilenweise in den Streifen x0..x1 packen. items: (ref, Größenschlüssel[, rot])."""
    x, y, rowh = x0, y0, 0.0
    for it in items:
        ref, key = it[0], it[1]
        rot = it[2] if len(it) > 2 else 0
        w, h = SIZE[key]
        if rot in (90, 270):
            w, h = h, w
        if x + w > x1 + 1e-6 and x > x0:
            x, y, rowh = x0, y + rowh + gap, 0.0
        at(ref, round(x + w / 2, 3), round(y + h / 2, 3), rot)
        x += w + gap
        rowh = max(rowh, h)
    return y + rowh


# ── Laden (oben links) ──
at("J1", 4.4, 14.0, 270)                       # USB-C, Öffnung zur linken Kante
pack(10.3, 9.0, 15.8, [("R1", "R0402"), ("R2", "R0402"), ("R4", "R0402"), ("R3", "R0805"), ("C1", "C0805")])
at("U1", 20.5, 13.0)
at("C2", 26.2, 10.0)
# Lade-LEDs als Reihe unter dem Laderegler (in der engen Spalte daneben kam der Router nicht durch)
pack(16.5, 17.6, 28.0, [("R5", "R0402"), ("D1", "0603"), ("R6", "R0402"), ("D2", "0603")])

# ── Akku / Schalter ──
at("J2", 7.5, 30.0, 270)
at("Q1", 13.5, 31.0)
at("J5", 18.5, 32.0)

# ── 5-V-Wandler ──
at("U2", 38.0, 14.0)
at("L1", 31.1, 13.0)
at("C3", 31.8, 19.6)
at("C4", 35.15, 19.4, 180)   # +VSYS-Pad rechts, direkt unter Pin 9
at("R7", 35.1, 10.7, 180)     # FSW-Widerstand: FSW-Pad rechts neben Pin 3, SW-Pad an der Spule
at("C6", 34.8, 17.4, 180)     # Bootstrap-Kondensator: BOOT-Pad rechts neben Pin 8
at("C5", 37.0, 9.6, 90)        # VCC-Kondensator direkt an Pin 1
at("C7", 37.25, 18.2, 270)     # Softstart-Kondensator direkt an Pin 10
at("C8", 42.2, 13.5, 90)
at("C9", 44.8, 13.5, 90)
at("C10", 47.4, 13.5, 90)
pack(33.0, 4.6, 48.5, [("R13", "0603"), ("R14", "R0402"), ("C92", "C0402"), ("R12", "0603"), ("R8", "R0402"), ("R9", "R0402"),
                       ("C11", "C0402"), ("R10", "R0402"), ("R11", "R0402"), ("C12", "0603")])

# ── +-15-V-Wandler ──
at("U4", 56.0, 14.0)
at("L2", 51.6, 7.6)
at("C16", 51.6, 3.4)
at("D3", 57.3, 5.4, 180)
at("C24", 62.0, 5.2, 90)
at("C25", 64.7, 5.2, 90)
at("C17", 51.0, 15.6, 90)
at("L3", 61.8, 16.6)
at("D4", 62.0, 21.4)
at("C26", 59.6, 25.2)
at("C27", 64.6, 25.2)
pack(49.0, 19.2, 58.0, [("R20", "R0402"), ("C18", "C0402"), ("C19", "C0402"), ("C20", "C0402"),
                        ("R22", "R0402"), ("C22", "C0402"), ("R23", "R0402"), ("C21", "0603"),
                        ("R24", "R0402"), ("C23", "C0402"), ("R25", "R0402")])

# ── ESP32 + 3,3 V ──
at("U12", 82.0, 13.5)
at("C102", 71.4, 5.8, 90)
at("C101", 69.8, 5.8, 90)
at("C100", 69.5, 10.6, 90)
pack(72.5, 24.6, 92.0, [("R80", "R0402"), ("C103", "0603"), ("R81", "R0402"), ("R82", "R0402"), ("R83", "R0402")])
at("U3", 76.0, 31.2)
at("C13", 69.5, 33.5, 90)
at("C14", 84.6, 30.6)
at("C15", 83.5, 33.6)
at("J4", 74.0, 38.2, 90)

# ── +-12-V-LDOs ──
at("U5", 40.0, 34.0)
at("FB1", 34.5, 31.2)
at("C28", 34.5, 33.6)
at("C32", 45.6, 32.0)
at("C30", 45.0, 34.7)
at("R26", 44.8, 37.0)
pack(38.0, 38.4, 43.0, [("R28", "R0402"), ("R29", "R0402")])
at("U6", 58.0, 34.0)
at("FB2", 52.5, 31.2)
at("C29", 52.5, 33.6)
at("C33", 63.6, 32.0)
at("C31", 63.0, 34.7)
at("R27", 62.8, 37.0)
pack(56.5, 29.4, 61.2, [("R30", "R0402"), ("R31", "R0402")])   # oberhalb, damit der SET-Pin frei bleibt

# ── Referenz und Analog-Hilfsspannungen ──
at("U7", 58.0, 44.5)
at("C34", 63.5, 43.5)
at("C35", 63.5, 45.5)
at("C36", 58.0, 47.3)
at("U13", 68.5, 44.6)
at("U14", 74.5, 44.6)
pack(77.5, 41.0, 92.0, [("C37", "0603"), ("C39", "C0805"), ("C41", "C0805")])
at("C38", 71.4, 45.6, 90)     # Bypass-Kondensator direkt an Pin 4 von U13
at("C40", 77.3, 45.6, 90)     # Bypass-Kondensator direkt an Pin 4 von U14

# ── Sensoranschluss, Eingangsschutz, INA849 (unten links) ──
at("J3", 30.0, 75.5, 180)                      # Pin 1 rechts; SIG- (Pin 4) links von SIG+ (Pin 3)
at("R41", 21.1, 69.5, 90)
at("R40", 26.4, 69.5, 90)
at("R43", 22.1, 65.3, 90)
at("R42", 25.4, 65.3, 90)
at("C51", 20.1, 61.8)
at("C52", 23.75, 61.8)
at("C50", 27.4, 61.8)
at("D6", 19.5, 58.2)
at("D5", 28.0, 58.2)
at("R50", 23.75, 57.4)
at("U15", 23.75, 52.3, 90)                     # Eingänge und Rg-Pins zeigen nach unten zum Schutz
at("C60", 20.8, 46.8)
at("C61", 18.0, 49.5, 90)
at("C62", 26.7, 46.8)
at("C63", 29.7, 49.5, 90)
at("U8", 34.5, 63.0)
pack(33.4, 66.4, 40.2, [("C43", "0603"), ("R32", "0603"), ("C44", "0603"), ("R33", "0603"), ("C42", "0603")])
pack(10.0, 68.2, 18.5, [("R45", "R0402"), ("R46", "R0402"), ("C53", "C0402"), ("R47", "0603")])
at("R44", 11.8, 65.6)
at("J6", 5.0, 60.0)
at("D8", 32.6, 57.6)           # Differenzklemme der Verstaerkereingaenge
at("R41B", 18.9, 69.5, 90)     # Alternativbestueckung zu R41
at("R48", 12.0, 40.0)

# ── Filter ──
at("U9", 42.0, 51.0)
pack(32.6, 45.0, 38.0, [("R60", "0603"), ("C70", "0603"), ("R61", "0603"), ("C71", "0603")])
pack(46.4, 45.0, 52.8, [("R62", "0603"), ("C72", "0603"), ("R63", "0603"), ("C73", "0603")])
at("C74", 40.0, 56.2)
at("C75", 43.6, 56.2)

# ── ADC + Sternpunkt ──
at("U10", 62.0, 52.0)
at("C80", 57.0, 50.3)
at("C81", 57.2, 52.6)
at("R70", 55.4, 55.3)
at("C83", 59.0, 55.3)
at("C82", 66.9, 50.3)
at("R74", 66.9, 48.6)
pack(66.0, 52.4, 70.0, [("R71", "R0402"), ("R72", "R0402"), ("R73", "R0402")])
at("D9", 58.2, 57.6)           # Schottky ADC_IN -> Referenz
at("R34", 63.5, 47.5)          # Serienwiderstand am Referenzausgang
at("NT1", 62.0, 57.2)
at("NT2", 64.5, 57.2)

# ── Bedienung ──
at("SW1", 75.5, 57.0)
at("SW2", 85.5, 57.0)
pack(71.0, 61.0, 90.5, [("R94", "R0402"), ("C110", "C0402"), ("R95", "R0402"), ("C111", "C0402"),
                        ("R90", "R0402"), ("D10", "0603"), ("R91", "R0402"), ("D11", "0603"),
                        ("R92", "R0402"), ("D12", "0603"), ("R93", "R0402"), ("D13", "0603")])

# ── Teensy + Testpunkte ──
at("U11", 102.0, 34.0)
at("D7", 106.0, 69.6)
at("C90", 100.5, 69.6)
at("C91", 97.0, 69.6)
# Testpunkte der Digital-/Rohspannungen als Feld unter dem Teensy
pack(88.0, 72.0, 112.0, [("TP%d" % i, "TP") for i in (2, 5, 6, 12, 13)], gap=0.5)
# Analoge Testpunkte direkt an der Quelle (kurze Leitungen, keine Antennen quer über die Platine)
at("TP1", 50.0, 62.0)     # AGND
at("TP3", 49.5, 37.0)     # +12V_CLEAN
at("TP4", 65.8, 38.6)     # -12V_CLEAN
at("TP7", 52.0, 41.5)     # +4V096_REF
at("TP8", 24.0, 44.0)     # INA_OUT
at("TP9", 48.5, 55.5)     # FILTER_OUT
at("TP10", 70.9, 41.5)    # +5V_A
at("TP11", 84.0, 45.5)    # +3V3_A
at("TP14", 42.0, 62.0)    # INA_REF
