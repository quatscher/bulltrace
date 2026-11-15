"""BullTrace Lite – Messkette: zwei Viertelbruecken und ein Piezofolien-Eingang an einem ADS131M04.

Datenblatt ADS131M04 (TI SBAS890D), am 11.11.2026 geprueft:
- Pinbelegung TSSOP-20 (PW) nach Tabelle 5-1
- Eingangsbereich bei Verstaerkung >= 8: hoechstens AVDD - 1,8 V (bei AVDD = 3,0 V also 1,2 V) -> die Bruecken
  bekommen ueber je 200 Ohm nur ca. 1,85 V, ihre Mittenspannung liegt dann bei ca. 0,92 V
- nur interne 1,2-V-Referenz, keine Referenz-Pins -> Kanal 2 misst die Brueckenspeisung 1 mit,
  die Firmware teilt Signal durch Speisung (ratiometrisch). Die Speisung 2 wird nicht gemessen (Kanal 3 gehoert
  der Piezofolie). Damit beide Speisungen gleich sind, traegt EXC2 dieselbe Last wie der Messteiler an EXC1
  (R38/R39, 4 kOhm; ohne sie waere EXC2 um 3,2 % hoeher). Restabweichung durch Toleranzen: ca. 0,2 %.
- absoluter Eingangsbereich (Tabelle 6.3): Verstaerkung 1/2/4: AGND - 1,3 V ... AVDD; ab 8: ... AVDD - 1,8 V
- Eingangswiderstand bei Verstaerkung 1/2/4: 330 kOhm x 4,096 MHz / fMOD (Gl. 4), hier ca. 338 kOhm
- Takt muss dauernd anliegen (0,3-8,4 MHz); hier 8,000 MHz vom ESP32 -> 31,25 kSPS (OSR 128) oder 62,5 kSPS (OSR 64)
- Rauschen bei Verstaerkung 32: 3,4 uV (32 kSPS) bzw. 5,6 uV (64 kSPS); Filter sinc3, -3 dB bei 0,262 x Datenrate
"""
C0402 = "Capacitor_SMD:C_0402_1005Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
PH3 = "Connector_JST:JST_PH_S3B-PH-SM4-TB_1x03-1MP_P2.00mm_Horizontal"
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
    # TLV9061IDBVR (TI SBOS839, Bild 5-1, am 15.11.2026 geprueft): 1 OUT, 2 V-, 3 IN+, 4 IN-, 5 V+
    d.symbol("OPAMP_SOT235", [("3", "IN+", PA), ("4", "IN-", PA), ("5", "V+", PI)], [("1", "OUT", PA), ("2", "V-", PI)])
    d.symbol("PIEZO_3P", [], [("1", "SIG", PA), ("2", "NC", "no_connect"), ("3", "RET", PA), ("MP", "MP", PA)], ref="J")

    s = d.sheet("L3_frontend", "Messkette: zwei Viertelbruecken, Kalibriersprung, ADS131M04")
    s.block("3.1 Bruecken (je ein Messstreifen 350R am Lauf, zwei Draehte + Schirm)",
            "Kanal 1 = Patronenlager, Kanal 2 = Muendung. Streifen zwischen EXC und SIG, quer zur Laufachse geklebt.\n"
            "Ergaenzungswiderstaende 348R (350R ist nicht lieferbar): fester Versatz ca. -2,7 mV, zieht die Firmware ab.\n"
            "R_x5 (200R) senkt die Brueckenspannung auf ca. 1,85 V (Eingangsbereich des Wandlers) und filtert mit C die Speisung.\n"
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
        chans.append(n)
    # Brueckenspeisung 1 geteilt durch 4 an einen Wandlerkanal mit Verstaerkung 1 (Bereich +/-1,2 V)
    s.r("R28", "3k0_0.1%", "EXC1", "EXC1_MON", fp=R0603)
    s.r("R29", "1k0_0.1%", "EXC1_MON", "GND", fp=R0603)
    s.c("C24", "100nF", "EXC1_MON", "GND")
    # gleiche Last an der Speisung 2 (wird nicht gemessen), damit EXC2 = EXC1 gilt
    s.r("R38", "3k0_0.1%", "EXC2", "EXC2_LOAD", fp=R0603)
    s.r("R39", "1k0_0.1%", "EXC2_LOAD", "GND", fp=R0603)

    s.block("3.3 Piezofolie (PVDF) mit Ladungsverstaerker - Versuchseingang neben den Messstreifen",
            "Folie zwischen SIG (Pin 1) und RET (Pin 3 = Masse, aeussere Elektrode als Schirm). Pin 2 ist frei: ein zweipoliger\n"
            "Stecker (Akku) schliesst so nie einen Stromkreis. Keine Speisung noetig.\n"
            "U7 haelt SIG auf 0,94 V und sammelt die Ladung auf C80: Ausgang = 0,94 V - Q / 100 nF (10 nC -> 100 mV).\n"
            "R81 entlaedt C80 mit 1 s Zeitkonstante (Abfall waehrend 2 ms: 0,2 %). Mehr Signal: C80 kleiner oder Verstaerkung im Wandler.\n"
            "Der Wandler misst Ausgang gegen die 0,94-V-Referenz; sie passt bei jeder Verstaerkung in den Eingangsbereich\n"
            "(Verstaerkung 8: 0,94 V + 0,15 V = 1,09 V, Grenze AVDD - 1,8 V = 1,14 V im unguenstigsten Fall).\n"
            "R85 - D7 - R80 wie an den Streifeneingaengen: R85 begrenzt den Strom in die Klemmdiode (4,2 V -> ca. 4 mA).\n"
            "LAYOUT: SIG-Leitung und Knoten an Pin 4 von U7 kurz, weg von Takt und SPI; C80/R81 direkt an U7.")
    s.ic("J5", "PIEZO_3P", "Piezofolie", PH3, {"SIG": "PZ_IN", "NC": None, "RET": "GND", "MP": "GND"})
    s.r("R85", "1k", "PZ_IN", "PZ_CL")
    s.ic("D7", "BAV199", "BAV199", SOT23, {"COM": "PZ_CL", "K": "+3V0_A", "A": "GND"})
    s.r("R80", "1k", "PZ_CL", "PZ_SUM")
    s.ic("U7", "OPAMP_SOT235", "TLV9061IDBVR", "Package_TO_SOT_SMD:SOT-23-5",
         {"IN+": "PZ_REF", "IN-": "PZ_SUM", "OUT": "PZ_OUT", "V+": "+3V0_A", "V-": "GND"})
    s.c("C80", "100nF_C0G", "PZ_SUM", "PZ_OUT", fp=C1206)
    s.r("R81", "10M", "PZ_SUM", "PZ_OUT", fp=R0603)
    s.c("C81", "100nF", "+3V0_A", "GND")
    # Referenz 0,94 V = 3,0 V x 10k / (22k + 10k)
    s.r("R82", "22k", "+3V0_A", "PZ_REF")
    s.r("R83", "10k", "PZ_REF", "GND")
    s.c("C82", "1uF_16V", "PZ_REF", "GND", fp=C0603)
    # 330R trennt den Verstaerker von der Last, mit 4n7 ca. 100 kHz; Fehler durch den Eingangswiderstand des Wandlers 0,1 %
    s.r("R84", "330R", "PZ_OUT", "PZ_ADC")
    s.c("C83", "4n7_C0G", "PZ_ADC", "PZ_REF", fp=C0603)

    s.block("3.2 Wandler ADS131M04 (4 Kanaele gleichzeitig, 24 Bit)",
            "Kanal 0/1: Bruecken 1/2 mit Verstaerkung 32. Kanal 2: Brueckenspeisung 1, Kanal 3: Piezofolie (beide Verstaerkung 1).\n"
            "Takt 8,000 MHz vom ESP32 (R60 daempft die Flanken). SYNC/RESET mit Pull-up, vom ESP32 schaltbar.\n"
            "LAYOUT: C60 (1 uF) direkt an AVDD/AGND, C61 an DVDD, C62 (220 nF) an CAP. Masse von Analog- und Digitalseite direkt am Chip verbinden.")
    s.ic("U6", "ADS131M04", "ADS131M04IPWR", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
         {"AIN0P": "AIN1_P", "AIN0N": "AIN1_N", "AIN1P": "AIN2_P", "AIN1N": "AIN2_N",
          "AIN2P": "EXC1_MON", "AIN2N": "GND", "AIN3P": "PZ_ADC", "AIN3N": "PZ_REF",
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
    for i, net in enumerate(["GND", "+3V3", "+3V0_A", "EXC1", "EXC2", "+VBAT", "PZ_ADC"]):
        s.tp("TP%d" % (i + 1), net)
