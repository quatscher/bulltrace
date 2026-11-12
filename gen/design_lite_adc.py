"""BullTrace Lite – Messkette: zwei Viertelbruecken an einem ADS131M04.

Datenblatt ADS131M04 (TI SBAS890D), am 11.11.2026 geprueft:
- Pinbelegung TSSOP-20 (PW) nach Tabelle 5-1
- Eingangsbereich bei Verstaerkung >= 8: hoechstens AVDD - 1,8 V (bei AVDD = 3,0 V also 1,2 V) -> die Bruecken
  bekommen ueber je 200 Ohm nur ca. 1,9 V, ihre Mittenspannung liegt dann bei ca. 0,95 V
- nur interne 1,2-V-Referenz, keine Referenz-Pins -> Kanaele 2 und 3 messen die Brueckenspeisungen mit,
  die Firmware teilt Signal durch Speisung (ratiometrisch)
- Takt muss dauernd anliegen (0,3-8,4 MHz); hier 8,000 MHz vom ESP32 -> 31,25 kSPS (OSR 128) oder 62,5 kSPS (OSR 64)
- Rauschen bei Verstaerkung 32: 3,4 uV (32 kSPS) bzw. 5,6 uV (64 kSPS); Filter sinc3, -3 dB bei 0,262 x Datenrate
"""
C0402 = "Capacitor_SMD:C_0402_1005Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
R0603 = "Resistor_SMD:R_0603_1608Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
PI, PA = "power_in", "passive"


def sheet_frontend(d, bridge):
    d.symbol("ADS131M04", [("3", "AIN0P", PA), ("4", "AIN0N", PA), ("6", "AIN1P", PA), ("5", "AIN1N", PA),
                           ("7", "AIN2P", PA), ("8", "AIN2N", PA), ("10", "AIN3P", PA), ("9", "AIN3N", PA),
                           ("1", "AVDD", PI), ("2", "AGND", PI)],
             [("12", "~{CS}", PA), ("14", "SCLK", PA), ("16", "DIN", PA), ("15", "DOUT", PA), ("13", "~{DRDY}", PA),
              ("17", "CLKIN", PA), ("11", "~{SYNC/RESET}", PA), ("18", "CAP", PA), ("20", "DVDD", PI), ("19", "DGND", PI)])
    d.symbol("BAV199", [("3", "COM", PA)], [("2", "K", PA), ("1", "A", PA)], ref="D")

    s = d.sheet("L3_frontend", "Messkette: zwei Viertelbruecken, Kalibriersprung, ADS131M04")
    s.block("3.1 Bruecken (je ein Messstreifen 350R am Lauf, zwei Draehte + Schirm)",
            "Kanal 1 = Patronenlager, Kanal 2 = Muendung. Streifen zwischen EXC und SIG, quer zur Laufachse geklebt.\n"
            "Ergaenzungswiderstaende 348R (350R ist nicht lieferbar): fester Versatz ca. -2,7 mV, zieht die Firmware ab.\n"
            "R_x5 (200R) senkt die Brueckenspannung auf ca. 1,9 V (Eingangsbereich des Wandlers) und filtert mit C die Speisung.\n"
            "Kalibriersprung: CALn = 1 schaltet 100k parallel zum unteren Brueckenwiderstand -> Verstimmung um 0,087 % der Brueckenspannung\n"
            "(entspricht ca. 1737 Mikrodehnung bei k = 2). Damit prueft die Firmware Verstaerkung und Verkabelung ohne Schuss.\n"
            "LAYOUT: Bruecken und Wandler weit weg von ESP32-Antenne und Regler-Eingang; SIG+/SIG- je Kanal als enges Paar.")
    chans = []
    for n in (1, 2):
        exc = "EXC%d" % n
        s.r("R%d5" % (n + 1), "200R_0.1%", "+3V0_A", exc, fp=R0603)
        s.c("C%d0" % (n + 1), "10uF_16V", exc, "GND", fp=C0805)
        p, m = bridge(s, n, exc)
        # Eingangsfilter und Schutz: 220R je Leitung, 4n7 differentiell (ca. 43 kHz), BAV199 gegen die Analogversorgung
        # Die Leitung zum Stecker ist geteilt: 110R, Klemmdiode, 110R - so begrenzt der zweite Widerstand den Strom in den Wandler
        s.r("R%d6" % (n + 1), "110R_0.1%", p, "CL%d_P" % n, fp=R0603)
        s.r("R7%d" % n, "110R_0.1%", "CL%d_P" % n, "AIN%d_P" % n, fp=R0603)
        s.r("R%d7" % (n + 1), "220R_0.1%", m, "AIN%d_N" % n, fp=R0603)
        s.c("C%d1" % (n + 1), "4n7_C0G", "AIN%d_P" % n, "AIN%d_N" % n, fp=C0603)
        s.c("C%d2" % (n + 1), "470pF_C0G", "AIN%d_P" % n, "GND")
        s.c("C%d3" % (n + 1), "470pF_C0G", "AIN%d_N" % n, "GND")
        s.ic("D%d" % (4 + n), "BAV199", "BAV199", SOT23, {"COM": "CL%d_P" % n, "K": "+3V0_A", "A": "GND"})
        # Brueckenspeisung geteilt durch 4 an einen Wandlerkanal mit Verstaerkung 1 (Bereich +/-1,2 V)
        s.r("R%d8" % (n + 1), "3k0_0.1%", exc, "EXC%d_MON" % n, fp=R0603)
        s.r("R%d9" % (n + 1), "1k0_0.1%", "EXC%d_MON" % n, "GND", fp=R0603)
        s.c("C%d4" % (n + 1), "100nF", "EXC%d_MON" % n, "GND")
        chans.append(n)

    s.block("3.2 Wandler ADS131M04 (4 Kanaele gleichzeitig, 24 Bit)",
            "Kanal 0/1: Bruecken 1/2 mit Verstaerkung 32. Kanal 2/3: Brueckenspeisungen 1/2 mit Verstaerkung 1.\n"
            "Takt 8,000 MHz vom ESP32 (R60 daempft die Flanken). SYNC/RESET mit Pull-up, vom ESP32 schaltbar.\n"
            "LAYOUT: C60 (1 uF) direkt an AVDD/AGND, C61 an DVDD, C62 (220 nF) an CAP. Masse von Analog- und Digitalseite direkt am Chip verbinden.")
    s.ic("U6", "ADS131M04", "ADS131M04IPWR", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
         {"AIN0P": "AIN1_P", "AIN0N": "AIN1_N", "AIN1P": "AIN2_P", "AIN1N": "AIN2_N",
          "AIN2P": "EXC1_MON", "AIN2N": "GND", "AIN3P": "EXC2_MON", "AIN3N": "GND",
          "AVDD": "+3V0_A", "AGND": "GND", "DVDD": "+3V3", "DGND": "GND", "CAP": "ADC_CAP",
          "~{CS}": "ADC_CS", "SCLK": "ADC_SCK", "DIN": "ADC_MOSI", "DOUT": "ADC_MISO_R", "~{DRDY}": "ADC_DRDY",
          "CLKIN": "ADC_CLK_R", "~{SYNC/RESET}": "ADC_RST"})
    s.c("C60", "1uF_16V", "+3V0_A", "GND", fp=C0603)
    s.c("C61", "1uF_16V", "+3V3", "GND", fp=C0603)
    s.c("C62", "220nF", "ADC_CAP", "GND")
    s.r("R60", "33R", "ADC_CLK", "ADC_CLK_R")
    s.r("R61", "33R", "ADC_MISO_R", "ADC_MISO")
    s.r("R62", "10k", "+3V3", "ADC_RST")
    s.r("R63", "10k", "+3V3", "ADC_CS")
    # definierte Pegel, solange der ESP32 im Reset oder Download-Modus ist (Datenblatt 9.1.1)
    s.r("R64", "100k", "ADC_CLK", "GND")
    s.r("R65", "100k", "ADC_SCK", "GND")
    s.r("R66", "100k", "ADC_MOSI", "GND")
    for i, net in enumerate(["GND", "+3V3", "+3V0_A", "EXC1", "EXC2", "+VBAT"]):
        s.tp("TP%d" % (i + 1), net)
