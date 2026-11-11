"""BullTrace / Pressure Trace – Schaltungsbeschreibung (Quelle der Wahrheit).

Aufruf:  python gen/build.py
Pinbelegungen stammen aus den Hersteller-Datenblättern (Stand 11/2026) und
wurden, wo vorhanden, gegen die KiCad-Standardbibliothek gegengeprüft.
"""
import kigen as k

R0402 = "Resistor_SMD:R_0402_1005Metric"
R0603 = "Resistor_SMD:R_0603_1608Metric"
R0805 = "Resistor_SMD:R_0805_2012Metric"
C0402 = "Capacitor_SMD:C_0402_1005Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
TANT_B = "Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B"
SOD123 = "Diode_SMD:D_SOD-123"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SOT235 = "Package_TO_SOT_SMD:SOT-23-5"
SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
LED0603 = "LED_SMD:LED_0603_1608Metric"

PI, PO, PA, NC = "power_in", "power_out", "passive", "no_connect"


def symbols(d):
    d.symbol("TP4056", [("4", "VCC", PI), ("8", "CE", PA), ("1", "TEMP", PA), ("2", "PROG", PA)],
             [("5", "BAT", PA), ("7", "~{CHRG}", PA), ("6", "~{STDBY}", PA), ("3", "GND", PI), ("9", "EP", PI)])
    d.symbol("TPS61088", [("9", "VIN", PI), ("2", "EN", PA), ("13", "MODE", PA), ("10", "SS", PA),
                          ("18", "COMP", PA), ("19", "ILIM", PA), ("3", "FSW", PA), ("1", "VCC", PA),
                          ("11", "NC", PA), ("12", "NC", PA)],
             [("4", "SW", PA), ("5", "SW", PA), ("6", "SW", PA), ("7", "SW", PA), ("8", "BOOT", PA),
              ("14", "VOUT", PA), ("15", "VOUT", PA), ("16", "VOUT", PA), ("17", "FB", PA),
              ("20", "AGND", PI), ("21", "PGND", PI)])
    d.symbol("TPS65131", [("4", "VIN", PI), ("5", "INN", PA), ("6", "INN", PA), ("8", "ENP", PA),
                          ("10", "ENN", PA), ("9", "PSP", PA), ("11", "PSN", PA), ("7", "BSW", PA),
                          ("17", "VREF", PA), ("21", "CP", PA), ("18", "CN", PA), ("12", "NC", NC), ("20", "NC", NC)],
             [("1", "INP", PA), ("24", "INP", PA), ("23", "VPOS", PA), ("22", "FBP", PA),
              ("13", "OUTN", PA), ("14", "OUTN", PA), ("15", "VNEG", PA), ("16", "FBN", PA),
              ("19", "AGND", PI), ("2", "PGND", PI), ("3", "PGND", PI), ("25", "EP", PI)])
    d.symbol("LT3045", [("1", "IN", PI), ("2", "IN", PI), ("3", "EN/UV", PA), ("5", "ILIM", PA), ("7", "SET", PA)],
             [("10", "OUT", PA), ("9", "OUTS", PA), ("6", "PGFB", PA), ("4", "PG", PA), ("8", "GND", PI), ("11", "EP_GND", PI)])
    d.symbol("LT3094", [("1", "IN", PI), ("2", "IN", PI), ("13", "EP_IN", PI), ("3", "EN/UV", PA),
                        ("6", "ILIM", PA), ("8", "SET", PA), ("7", "VIOC", PA)],
             [("11", "OUT", PA), ("12", "OUT", PA), ("10", "OUTS", PA), ("5", "PGFB", PA), ("4", "PG", PA), ("9", "GND", PI)])
    d.symbol("REF5040", [("2", "VIN", PI), ("5", "TRIM/NR", PA), ("3", "TEMP", PA), ("1", "DNC", NC)],
             [("6", "VOUT", PA), ("4", "GND", PI), ("7", "NC", NC), ("8", "DNC", NC)])
    d.symbol("AMS1117-3.3", [("3", "VIN", PI), ("1", "GND", PI)], [("2", "VOUT", PA)])
    d.symbol("LP2985", [("1", "VIN", PI), ("3", "ON/~{OFF}", PA), ("2", "GND", PI)], [("5", "VOUT", PA), ("4", "BYPASS", PA)])
    d.symbol("PMOS_GSD", [("1", "G", PA)], [("3", "D", PA), ("2", "S", PA)], ref="Q")
    d.symbol("OPA2192", [("3", "+IN_A", PA), ("2", "-IN_A", PA), ("5", "+IN_B", PA), ("6", "-IN_B", PA)],
             [("1", "OUT_A", PA), ("7", "OUT_B", PA), ("8", "V+", PI), ("4", "V-", PI)])
    d.symbol("INA849", [("4", "+IN", PA), ("1", "-IN", PA), ("2", "RG", PA), ("3", "RG", PA)],
             [("7", "OUT", PA), ("6", "REF", PA), ("8", "+VS", PI), ("5", "-VS", PI)])
    d.symbol("BAV199", [("3", "COM", PA)], [("2", "K", PA), ("1", "A", PA)], ref="D")
    d.symbol("ADS8866", [("3", "AINP", PA), ("4", "AINN", PA), ("1", "REF", PA), ("2", "AVDD", PI), ("5", "GND", PI)],
             [("6", "CONVST", PA), ("8", "SCLK", PA), ("7", "DOUT", PA), ("9", "DIN", PA), ("10", "DVDD", PI)])
    left = ["GND", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12",
            "3V3", "24", "25", "26", "27", "28", "29", "30", "31", "32"]
    right = ["VIN", "GND2", "3V3_2", "23", "22", "21", "20", "19", "18", "17", "16", "15", "14", "13",
             "GND3", "41", "40", "39", "38", "37", "36", "35", "34", "33"]
    d.symbol("Teensy41", [(n, n, PA) for n in left], [(n, n, PA) for n in right])
    d.symbol("SENSOR_8P", [], [("1", "EXC+", PA), ("2", "AGND", PA), ("3", "SIG+", PA), ("4", "SIG-", PA),
                               ("5", "GUN_GND", PA), ("6", "1WIRE", PA), ("7", "3V3", PA), ("8", "DGND", PA)], ref="J")
    d.symbol("CONN_2P", [], [("1", "1", PA), ("2", "2", PA)], ref="J")
    d.symbol("CONN_1P", [], [("1", "1", PA)], ref="J")
    d.symbol("ESP_PROG_6P", [], [("1", "GND", PA), ("2", "TXD0", PA), ("3", "RXD0", PA),
                                 ("4", "EN", PA), ("5", "IO0", PA), ("6", "3V3", PA)], ref="J")


def sheet01(d):
    s = d.sheet("01_power_supply", "Stromversorgung: USB-C, LiPo, 5 V, 3,3 V, +/-15 V, +/-12 V, Referenz")

    s.block("1.1 USB-C-Ladeeingang und LiPo-Lader (TP4056, ca. 580 mA)",
            "CC1/CC2 je 5,1 k nach Masse (USB-C-Senke). CE an VCC, TEMP an Masse (kein NTC).\n"
            "Akku MUSS eine eigene Schutzschaltung haben (kein Unterspannungsschutz auf der Platine). Zum Laden Geraet ausschalten.\n"
            "Q1 = Verpolschutz Akku. J5 = externer Ein/Aus-Schalter (Gehäuse), schaltet +VBAT auf +VSYS.")
    s.ic("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB_C_16P",
         "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
         {"A1": "DGND", "A12": "DGND", "B1": "DGND", "B12": "DGND", "SH": "DGND",
          "A4": "+VBUS", "A9": "+VBUS", "B4": "+VBUS", "B9": "+VBUS",
          "A5": "USB_CC1", "B5": "USB_CC2", "A6": None, "A7": None, "B6": None, "B7": None, "A8": None, "B8": None})
    s.ic("U1", "TP4056", "TP4056", "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm_ThermalVias",
         {"VCC": "CHG_VCC", "CE": "CHG_VCC", "TEMP": "DGND", "PROG": "CHG_PROG", "BAT": "+VBAT",
          "~{CHRG}": "CHG_LED_R", "~{STDBY}": "CHG_LED_G", "GND": "DGND", "EP": "DGND"})
    s.ic("Q1", "PMOS_GSD", "AO3401A", SOT23, {"G": "DGND", "D": "BAT_RAW", "S": "+VBAT"})
    s.ic("J2", "CONN_2P", "JST-PH_Akku", "Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal",
         {"1": "BAT_RAW", "2": "DGND"})
    s.ic("J5", "CONN_2P", "JST-XH_Schalter", "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
         {"1": "+VBAT", "2": "+VSYS"})
    s.r("R1", "5k1", "USB_CC1", "DGND")
    s.r("R2", "5k1", "USB_CC2", "DGND")
    s.r("R3", "0R47", "+VBUS", "CHG_VCC", fp=R0805)
    s.c("C1", "10uF_16V_X7R", "CHG_VCC", "DGND", fp=C0805)
    s.r("R4", "2k0_1%", "CHG_PROG", "DGND")
    s.c("C2", "10uF_16V_X7R", "+VBAT", "DGND", fp=C0805)
    s.r("R5", "1k", "CHG_VCC", "CHG_LED_RA")
    s.led("D1", "LED_rot_Laden", "CHG_LED_R", "CHG_LED_RA", fp=LED0603)
    s.r("R6", "1k", "CHG_VCC", "CHG_LED_GA")
    s.led("D2", "LED_gruen_Voll", "CHG_LED_G", "CHG_LED_GA", fp=LED0603)
    s.flag("+VBUS"); s.flag("CHG_VCC"); s.flag("+VBAT"); s.flag("BAT_RAW"); s.flag("+VSYS"); s.flag("DGND")

    s.block("1.2 5-V-Aufwaertswandler TPS61088 (ca. 500 kHz, erzwungener PWM-Betrieb)",
            "Vout = 1,204 V x (1 + 182k/57,6k) = 5,01 V. L1: Saettigungsstrom > Strombegrenzung (130k -> ca. 7,5 A).\n"
            "LAYOUT: SW-Knoten so klein wie moeglich, C3/C4 direkt an VIN, C8-C10 direkt an VOUT/PGND, Masseflaeche unter dem IC.")
    s.ic("U2", "TPS61088", "TPS61088RHLR", "Package_DFN_QFN:Texas_VQFN-RHL-20_ThermalVias",
         {"9": "+VSYS", "2": "BST_EN", "13": "DGND", "10": "BST_SS", "18": "BST_COMP", "19": "BST_ILIM",
          "3": "BST_FSW", "1": "BST_VCC", "11": "DGND", "12": "DGND",
          "4": "BST_SW", "5": "BST_SW", "6": "BST_SW", "7": "BST_SW", "8": "BST_BOOT",
          "14": "+5V_DIG", "15": "+5V_DIG", "16": "+5V_DIG", "17": "BST_FB", "20": "DGND", "21": "DGND"})
    s.l("L1", "2u2_Isat>=9A", "+VSYS", "BST_SW", fp="Inductor_SMD:L_Coilcraft_XAL5030-XXX")
    s.c("C3", "22uF_10V_X7R", "+VSYS", "DGND", fp=C1206)
    s.c("C4", "100nF", "+VSYS", "DGND")
    s.c("C5", "4u7_16V", "BST_VCC", "DGND", fp=C0603)
    s.c("C6", "100nF", "BST_BOOT", "BST_SW")
    s.c("C7", "47nF", "BST_SS", "DGND")
    s.r("R12", "100k", "+VSYS", "BST_EN", fp=R0603)   # EN ueber Widerstand: kein breiter Leiter am feinen Pin
    s.r("R7", "324k_1%", "BST_FSW", "BST_SW")
    s.r("R8", "130k_1%", "BST_ILIM", "DGND")
    s.r("R9", "12k", "BST_COMP", "BST_COMP_RC")
    s.c("C11", "6n8", "BST_COMP_RC", "DGND")
    s.r("R10", "182k_1%", "+5V_DIG", "BST_FB")
    s.r("R11", "57k6_1%", "BST_FB", "DGND")
    s.c("C8", "22uF_16V_X7R", "+5V_DIG", "DGND", fp=C1206)
    s.c("C9", "22uF_16V_X7R", "+5V_DIG", "DGND", fp=C1206)
    s.c("C10", "22uF_16V_X7R", "+5V_DIG", "DGND", fp=C1206)
    s.c("C12", "1uF_16V", "+5V_DIG", "DGND", fp=C0603)
    s.flag("+5V_DIG")
    # Akkuspannung halbiert an den Teensy (Pin 14 = A0): Firmware kann vor Tiefentladung warnen
    s.r("R13", "100k_1%", "+VSYS", "VBAT_SENSE", fp=R0603)
    s.r("R14", "100k_1%", "VBAT_SENSE", "DGND")
    s.c("C92", "100nF", "VBAT_SENSE", "DGND")

    s.block("1.3 3,3-V-Logikversorgung AMS1117-3.3 (ESP32 + ADC-Digitalseite)",
            "Tab = VOUT (nicht Masse!). Ausgang braucht Tantal 22 uF. Der 3V3-Pin des Teensy bleibt unbeschaltet.")
    s.ic("U3", "AMS1117-3.3", "AMS1117-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2",
         {"VIN": "+5V_DIG", "GND": "DGND", "VOUT": "+3V3"})
    s.c("C13", "10uF_16V_X7R", "+5V_DIG", "DGND", fp=C0805)
    s.cpol("C14", "22uF_10V_Tantal", "+3V3", "DGND", TANT_B)
    s.c("C15", "100nF", "+3V3", "DGND")
    s.flag("+3V3")

    s.block("1.4 +/-14-V-Wandler TPS65131 (Aufwaerts + invertierend, je 4,7 uH und Schottky)",
            "+: 1,213 V x (1 + 1M/95,3k) = +13,9 V.   -: -1,213 V x 1,24M/107k = -14,1 V (R25 geht an VREF, nicht an Masse). IC-Grenze: +/-15 V.\n"
            "Notbetrieb bei Stoerproblemen: R20 entfernen (Wandler aus) und +/-14 V vom Labornetzteil an TP12/TP13 einspeisen. PSP/PSN an Masse = feste Frequenz. ENP/ENN liegen an der gefilterten Versorgung PN_VIN. Netznamen +12V_RAW/-12V_RAW = Rohspannungen (ca. +/-14 V) vor den LDOs.\n"
            "LAYOUT: Spulen, Dioden, Ein- und Ausgangskondensatoren so dicht wie moeglich am IC, durchgehende Masseflaeche unter dem IC.")
    s.ic("U4", "TPS65131", "TPS65131RGER", "Package_DFN_QFN:VQFN-24-1EP_4x4mm_P0.5mm_EP2.45x2.45mm_ThermalVias",
         {"4": "PN_VIN", "5": "+5V_DIG", "6": "+5V_DIG", "8": "PN_VIN", "10": "PN_VIN", "9": "DGND", "11": "DGND",
          "7": None, "17": "PN_VREF", "21": "PN_CP", "18": "PN_CN", "12": None, "20": None,
          "1": "PN_INP", "24": "PN_INP", "23": "+12V_RAW", "22": "PN_FBP",
          "13": "PN_OUTN", "14": "PN_OUTN", "15": "-12V_RAW", "16": "PN_FBN",
          "19": "DGND", "2": "DGND", "3": "DGND", "25": "DGND"})
    s.l("L2", "4u7_Isat>=2.2A", "+5V_DIG", "PN_INP", fp="Inductor_SMD:L_Bourns-SRN4018")
    s.l("L3", "4u7_Isat>=2.2A", "PN_OUTN", "DGND", fp="Inductor_SMD:L_Bourns-SRN4018")
    s.d("D3", "B5819W_40V_1A", "+12V_RAW", "PN_INP", SOD123)
    s.d("D4", "B5819W_40V_1A", "PN_OUTN", "-12V_RAW", SOD123)
    s.c("C16", "4u7_10V_X7R", "+5V_DIG", "DGND", fp=C0805)
    s.c("C17", "4u7_10V_X7R", "+5V_DIG", "DGND", fp=C0805)
    s.r("R20", "100R", "+5V_DIG", "PN_VIN")
    s.c("C18", "100nF", "PN_VIN", "DGND")
    s.c("C19", "220nF", "PN_VREF", "DGND")
    s.c("C20", "10nF", "PN_CP", "DGND")
    s.c("C21", "4n7_C0G", "PN_CN", "DGND", fp=C0603)
    s.r("R22", "1M0_1%", "+12V_RAW", "PN_FBP")
    s.r("R23", "95k3_1%", "PN_FBP", "DGND")
    s.c("C22", "6p8_C0G", "+12V_RAW", "PN_FBP")
    s.r("R24", "1M24_1%", "-12V_RAW", "PN_FBN")
    s.r("R25", "107k_1%", "PN_FBN", "PN_VREF")
    s.c("C23", "6p2_C0G", "-12V_RAW", "PN_FBN")
    s.c("C24", "10uF_25V_X7R", "+12V_RAW", "DGND", fp=C1206)
    s.c("C25", "10uF_25V_X7R", "+12V_RAW", "DGND", fp=C1206)
    s.c("C26", "10uF_25V_X7R", "-12V_RAW", "DGND", fp=C1206)
    s.c("C27", "10uF_25V_X7R", "-12V_RAW", "DGND", fp=C1206)
    s.flag("+12V_RAW"); s.flag("-12V_RAW"); s.flag("PN_VIN")

    s.block("1.5 Rauscharme +/-12-V-LDOs LT3045 / LT3094 mit Ferrit-Vorfilter (KRITISCH)",
            "Vout = 100 uA x 120k = 12,0 V. PGFB-Teiler 432k/12,4k aktiviert den Schnellstart. ILIM an Masse = intern begrenzt.\n"
            "ACHTUNG: Exposed Pad des LT3094 (Pin 13) liegt auf dem negativen Eingang, NICHT auf Masse.\n"
            "LAYOUT: OUTS direkt am Ausgangskondensator, Masse von Cset direkt an Masse von Cout. +/-12V_CLEAN kommen erst nach dem TPS65131 hoch.")
    s.ic("U5", "LT3045", "LT3045EDD", "Package_DFN_QFN:DFN-10-1EP_3x3mm_P0.5mm_EP1.65x2.38mm",
         {"1": "LDO_P_IN", "2": "LDO_P_IN", "3": "LDO_P_IN", "5": "AGND", "7": "LDO_P_SET",
          "10": "+12V_CLEAN", "9": "+12V_CLEAN", "6": "LDO_P_PGFB", "4": None, "8": "AGND", "11": "AGND"})
    s.ic("U6", "LT3094", "LT3094EDD", "Package_DFN_QFN:DFN-12-1EP_3x3mm_P0.45mm_EP1.65x2.38mm",
         {"1": "LDO_N_IN", "2": "LDO_N_IN", "13": "LDO_N_IN", "3": "LDO_N_IN", "6": "AGND", "8": "LDO_N_SET", "7": None,
          "11": "-12V_CLEAN", "12": "-12V_CLEAN", "10": "-12V_CLEAN", "5": "LDO_N_PGFB", "4": None, "9": "AGND"})
    s.fb("FB1", "600R@100MHz", "+12V_RAW", "LDO_P_IN")
    s.fb("FB2", "600R@100MHz", "-12V_RAW", "LDO_N_IN")
    s.c("C28", "10uF_25V_X7R", "LDO_P_IN", "AGND", fp=C1206)
    s.c("C29", "10uF_25V_X7R", "LDO_N_IN", "AGND", fp=C1206)
    s.r("R26", "120k_0.1%", "LDO_P_SET", "AGND", fp=R0603)
    s.c("C30", "4u7_25V_X7R", "LDO_P_SET", "AGND", fp=C0805)
    s.r("R27", "120k_0.1%", "LDO_N_SET", "AGND", fp=R0603)
    s.c("C31", "4u7_25V_X7R", "LDO_N_SET", "AGND", fp=C0805)
    s.r("R28", "432k_1%", "+12V_CLEAN", "LDO_P_PGFB")
    s.r("R29", "12k4_1%", "LDO_P_PGFB", "AGND")
    s.r("R30", "432k_1%", "-12V_CLEAN", "LDO_N_PGFB")
    s.r("R31", "12k4_1%", "LDO_N_PGFB", "AGND")
    s.c("C32", "22uF_25V_X5R", "+12V_CLEAN", "AGND", fp=C1206)
    s.c("C33", "22uF_25V_X5R", "-12V_CLEAN", "AGND", fp=C1206)
    s.flag("LDO_P_IN"); s.flag("LDO_N_IN"); s.flag("+12V_CLEAN"); s.flag("-12V_CLEAN"); s.flag("AGND")

    s.block("1.6 Praezisionsreferenz REF5040 (4,096 V) und saubere Analog-Hilfsspannungen",
            "+5V_A (aus +12V_CLEAN) versorgt Filter/ADC-Treiber: dessen Ausgang kann so nie ueber 5 V -> Schutz des ADC-Eingangs.\n"
            "+3V3_A versorgt AVDD des ADS8866 (zulaessig 2,7-3,6 V, absolut max. 4 V!).")
    s.ic("U7", "REF5040", "REF5040AIDGKR", "Package_SO:VSSOP-8_3x3mm_P0.65mm",
         {"2": "+12V_CLEAN", "5": "REF_NR", "3": None, "1": None, "6": "REF_OUT", "4": "AGND", "7": None, "8": None})
    s.r("R34", "1R0", "REF_OUT", "+4V096_REF", fp=R0603)   # ESR-Ersatz: REF5040 will 1-1,5 Ohm am Ausgangskondensator
    s.ic("U13", "LP2985", "LP2985-50DBVR", SOT235,
         {"VIN": "+12V_CLEAN", "ON/~{OFF}": "+12V_CLEAN", "GND": "AGND", "VOUT": "+5V_A", "BYPASS": "LDO5A_BYP"})
    s.ic("U14", "LP2985", "LP2985-33DBVR", SOT235,
         {"VIN": "+5V_A", "ON/~{OFF}": "+5V_A", "GND": "AGND", "VOUT": "+3V3_A", "BYPASS": "LDO3A_BYP"})
    s.c("C34", "1uF_25V_X7R", "+12V_CLEAN", "AGND", fp=C0603)
    s.c("C35", "1uF_16V_X7R", "REF_NR", "AGND", fp=C0603)
    s.c("C36", "1uF_16V_X7R", "+4V096_REF", "AGND", fp=C0603)
    s.c("C37", "1uF_25V_X7R", "+12V_CLEAN", "AGND", fp=C0603)
    s.c("C38", "10nF", "LDO5A_BYP", "AGND")
    s.c("C39", "4u7_10V_X7R", "+5V_A", "AGND", fp=C0805)
    s.c("C40", "10nF", "LDO3A_BYP", "AGND")
    s.c("C41", "4u7_10V_X7R", "+3V3_A", "AGND", fp=C0805)
    s.flag("+4V096_REF"); s.flag("+5V_A"); s.flag("+3V3_A")

    s.block("1.7 Bruecken-Speisepuffer und Mittenspannung (OPA2192 an +/-12 V)",
            "A: Puffer 4,096 V -> +5V_BRIDGE (Netzname historisch, Spannung = 4,096 V), entlastet die Referenz (ca. 12 mA Brueckenstrom).\n"
            "B: gepufferte 2,048 V fuer den REF-Pin des INA849 (Ausgang ruht in ADC-Mitte, damit Offsets beider Vorzeichen messbar bleiben).")
    s.ic("U8", "OPA2192", "OPA2192IDR", SOIC8,
         {"+IN_A": "+4V096_REF", "-IN_A": "+5V_BRIDGE", "OUT_A": "+5V_BRIDGE",
          "+IN_B": "VMID_DIV", "-IN_B": "INA_REF", "OUT_B": "INA_REF", "V+": "+12V_CLEAN", "V-": "-12V_CLEAN"})
    s.r("R32", "10k_0.1%_25ppm", "+4V096_REF", "VMID_DIV", fp=R0603)
    s.r("R33", "10k_0.1%_25ppm", "VMID_DIV", "AGND", fp=R0603)
    s.c("C42", "1uF_16V_X7R", "VMID_DIV", "AGND", fp=C0603)
    s.c("C43", "100nF_25V", "+12V_CLEAN", "AGND", fp=C0603)
    s.c("C44", "100nF_25V", "-12V_CLEAN", "AGND", fp=C0603)


def sheet02(d):
    s = d.sheet("02_dms_input", "DMS-Eingang: Brueckenergaenzung, HF-Filter, Eingangsschutz")
    s.block("2.1 Brueckenergaenzung und Eingangsschutz",
            "R40/R41: 350R 0,05 % 5 ppm/K - definieren die Brueckensymmetrie, NICHT durch guenstigere ersetzen.\n"
            "Standard wie beim Pressure Trace: EIN Messstreifen (350R, quer zur Laufachse ueber der Patronenlagermitte) zwischen Speisung und SIG+.\n"
            "Der Vergleichszweig R41B/R41 sitzt fest auf der Platine; SIG- (J3 Pin 4) bleibt dann am Stecker frei.\n"
            "Variante mit zweitem Streifen statt R41B (Speisung -> SIG-): R41B nicht bestuecken. Erfahrung anderer Erbauer: bewegte Kompensationsstreifen rauschen beim Rueckstoss.\n"
            "Schutz: 220R Serie begrenzt den Strom, D5/D6 klemmen auf +/-12V_CLEAN, D8 begrenzt die Differenzspannung auf ca. 0,6 V (INA849: max. +/-1 V, 10 mA).\n"
            "HF-Filter: 2n2 differentiell + 2 x 220p gegen AGND, alle C0G (X7R waere mikrofonisch). Grenzfrequenz ca. 85 kHz.\n"
            "LAYOUT: SIG_P/SIG_N als eng gefuehrtes, symmetrisches Paar; Guard/AGND-Flaeche drumherum, weit weg von den Schaltreglern.")
    s.ic("D5", "BAV199", "BAV199", SOT23, {"COM": "INA_IN_P", "K": "+12V_CLEAN", "A": "-12V_CLEAN"})
    s.ic("D6", "BAV199", "BAV199", SOT23, {"COM": "INA_IN_N", "K": "+12V_CLEAN", "A": "-12V_CLEAN"})
    # antiparallel zwischen den Eingaengen: INA849 vertraegt bei G > 50 nur +/-1 V Differenzspannung
    s.ic("D8", "BAV199", "BAV199", SOT23, {"COM": "INA_IN_P", "K": "INA_IN_N", "A": "INA_IN_N"})
    s.r("R40", "350R_0.05%_5ppm", "SIG_P", "AGND", fp=R0805)
    s.r("R41", "350R_0.05%_5ppm", "SIG_N", "AGND", fp=R0805)
    # Fester Vergleichszweig auf der Platine (Viertelbruecke mit einem Messstreifen am Lauf)
    s.r("R41B", "350R_0.05%_5ppm", "+5V_BRIDGE", "SIG_N", fp=R0805)
    s.r("R42", "220R_0.1%_25ppm", "SIG_P", "INA_IN_P", fp=R0603)
    s.r("R43", "220R_0.1%_25ppm", "SIG_N", "INA_IN_N", fp=R0603)
    s.c("C50", "220pF_C0G", "INA_IN_P", "AGND", fp=C0603)
    s.c("C51", "220pF_C0G", "INA_IN_N", "AGND", fp=C0603)
    s.c("C52", "2n2_C0G", "INA_IN_P", "INA_IN_N", fp=C0603)

    s.block("2.2 Gewehr-Erdung und Temperatursensor-Leitung (DS18B20 sitzt am Lauf)",
            "R_gun verhindert statische Aufladung; Krokodilklemme am Gewehr. 1-Wire: Pull-up 2k2, 100R Serienschutz, eigene Rueckleitung SENS_GND (ueber R48 an DGND).")
    s.r("R44", "100R_1%_0.25W", "GUN_GND", "GND_STAR", fp=R0805)
    s.r("R45", "2k2", "ONEWIRE_EXT", "SENS_3V3")
    s.r("R46", "100R", "ONEWIRE_EXT", "ONEWIRE")
    s.r("R47", "22R", "+3V3", "SENS_3V3", fp=R0603)
    s.c("C53", "100nF", "SENS_3V3", "SENS_GND")
    s.r("R48", "0R", "SENS_GND", "DGND", fp=R0603)


def sheet03(d):
    s = d.sheet("03_amplifier", "Instrumentenverstaerker INA849 (G = 200)")
    s.block("3.1 INA849",
            "G = 1 + 6k/Rg = 1 + 6000/30,1 = 200,3.  REF liegt auf gepufferten 2,048 V (INA_REF).\n"
            "Auslegung: ca. 750 Mikrodehnung (Gewehrpatrone) -> 1,5 mV an der Bruecke -> 0,3 V am ADC. Ruheversatz durch Streifentoleranz (0,3 %) bis ca. +/-0,7 V;\n"
            "die Firmware zieht den Ruhepegel vor dem Schuss ab. Fuer mehr Aufloesung Rg = 20R (G = 300), fuer mehr Reserve 60R4 (G = 100).\n"
            "LAYOUT: Rg < 5 mm an Pin 2/3, minimale und symmetrische Streukapazitaet, keine Vias. 100 nF direkt an den Versorgungspins.")
    s.ic("U15", "INA849", "INA849IDR", SOIC8,
         {"+IN": "INA_IN_P", "-IN": "INA_IN_N", "2": "RG_A", "3": "RG_B",
          "OUT": "INA_OUT", "REF": "INA_REF", "+VS": "+12V_CLEAN", "-VS": "-12V_CLEAN"})
    s.r("R50", "30R1_0.05%_10ppm", "RG_A", "RG_B", fp=R0805)
    s.c("C60", "100nF_25V", "+12V_CLEAN", "AGND", fp=C0603)
    s.c("C61", "10uF_25V_X7R", "+12V_CLEAN", "AGND", fp=C1206)
    s.c("C62", "100nF_25V", "-12V_CLEAN", "AGND", fp=C0603)
    s.c("C63", "10uF_25V_X7R", "-12V_CLEAN", "AGND", fp=C1206)


def sheet04(d):
    s = d.sheet("04_filter", "Anti-Alias-Filter: Sallen-Key 4. Ordnung, Butterworth 30 kHz")
    s.block("4.1 Filter (OPA2192 an +5V_A, Ausgang kann 0...5 V nicht verlassen)",
            "Stufe 1: 4k75 / 1k82, 2n2 (Rueckkopplung) / 1n5 -> f0 = 29,8 kHz, Q = 0,54\n"
            "Stufe 2: 3k16 / 887R, 10n (Rueckkopplung) / 1n0 -> f0 = 30,1 kHz, Q = 1,31\n"
            "Widerstaende 1 % 25 ppm/K, Kondensatoren C0G. LAYOUT: Kondensatoren < 5 mm vom OpAmp.")
    s.ic("U9", "OPA2192", "OPA2192IDR", SOIC8,
         {"+IN_A": "F1_P", "-IN_A": "F1_OUT", "OUT_A": "F1_OUT",
          "+IN_B": "F2_P", "-IN_B": "FILTER_OUT", "OUT_B": "FILTER_OUT", "V+": "+5V_A", "V-": "AGND"})
    s.r("R60", "4k75_1%_25ppm", "INA_OUT", "F1_MID", fp=R0603)
    s.r("R61", "1k82_1%_25ppm", "F1_MID", "F1_P", fp=R0603)
    s.c("C70", "2n2_C0G", "F1_MID", "F1_OUT", fp=C0603)
    s.c("C71", "1n5_C0G", "F1_P", "AGND", fp=C0603)
    s.r("R62", "3k16_1%_25ppm", "F1_OUT", "F2_MID", fp=R0603)
    s.r("R63", "887R_1%_25ppm", "F2_MID", "F2_P", fp=R0603)
    s.c("C72", "10nF_C0G", "F2_MID", "FILTER_OUT", fp=C0603)
    s.c("C73", "1n0_C0G", "F2_P", "AGND", fp=C0603)
    s.c("C74", "100nF", "+5V_A", "AGND", fp=C0603)
    s.c("C75", "1uF_16V_X7R", "+5V_A", "AGND", fp=C0603)


def sheet05(d):
    s = d.sheet("05_adc", "ADC ADS8866 (16 Bit, 100 kSPS, 3-Draht-Betrieb)")
    s.block("5.1 ADS8866",
            "AVDD = +3V3_A (2,7-3,6 V!), DVDD = +3V3 ueber 10R entkoppelt, REF = 4,096 V. DIN fest an DVDD = 3-Draht-CS-Betrieb.\n"
            "Eingang: 68R + 10 nF C0G; 68R begrenzt den Strom in die Schutzdioden (< 10 mA bei 5 V Treiberausgang), D9 entlastet sie beim Einschalten.\n"
            "R71/R72 = 470R: begrenzen den Strom, falls der Teensy (am USB) Pegel anlegt, waehrend die Platine aus ist.\n"
            "LAYOUT: C80 (10 uF) < 2,5 mm am REF-Pin, C81/C82 < 5 mm an AVDD/DVDD ohne Via dazwischen. Sternpunkt AGND/DGND nahe Pin 5.")
    s.ic("U10", "ADS8866", "ADS8866IDGSR", "Package_SO:MSOP-10_3x3mm_P0.5mm",
         {"AINP": "ADC_IN", "AINN": "AGND", "REF": "+4V096_REF", "AVDD": "+3V3_A", "GND": "AGND",
          "CONVST": "ADC_CNV_R", "SCLK": "ADC_SCK_R", "DOUT": "ADC_SDO_R", "DIN": "+3V3_ADC", "DVDD": "+3V3_ADC"})
    s.r("R74", "10R", "+3V3", "+3V3_ADC")
    s.flag("+3V3_ADC")
    s.r("R70", "68R_1%", "FILTER_OUT", "ADC_IN", fp=R0603)
    s.c("C83", "10nF_C0G", "ADC_IN", "AGND", fp=C0603)
    # leitet Ueberstrom am ADC vorbei in die Referenz (Einschalten: Treiber schon aktiv, Referenz noch nicht oben)
    s.d("D9", "BAT54WS", "+4V096_REF", "ADC_IN", "Diode_SMD:D_SOD-323")
    s.c("C80", "22uF_16V_X5R", "+4V096_REF", "AGND", fp=C0805)
    s.c("C81", "1uF_16V_X7R", "+3V3_A", "AGND", fp=C0603)
    s.c("C82", "1uF_16V_X7R", "+3V3_ADC", "AGND", fp=C0603)
    s.r("R71", "470R", "ADC_CNV", "ADC_CNV_R")
    s.r("R72", "470R", "ADC_SCK", "ADC_SCK_R")
    s.r("R73", "33R", "ADC_SDO_R", "ADC_SDO")


def sheet06(d):
    s = d.sheet("06_teensy", "Teensy 4.1 (gesteckt auf Buchsenleisten)")
    s.block("6.1 Teensy 4.1",
            "SPI1: 0 = CS1 (CONVST), 1 = MISO1, 27 = SCK1. Serial2: 7 = RX2, 8 = TX2. Der 3V3-Pin bleibt offen (eigener Regler des Teensy).\n"
            "D7 entkoppelt VIN: beim Flashen ueber USB speist der Teensy nicht in +5V_DIG zurueck.")
    nets = {n: None for n in ["3V3", "3V3_2", "6", "13", "15", "16", "17", "18", "19", "20", "21", "22", "23",
                              "24", "25", "26", "28", "29", "30", "31", "32", "33", "34", "35", "36", "37", "38", "39", "40", "41"]}
    nets.update({"GND": "DGND", "GND2": "DGND", "GND3": "DGND", "VIN": "TEENSY_VIN",
                 "0": "ADC_CNV", "1": "ADC_SDO", "27": "ADC_SCK",
                 "7": "UART2_RX", "8": "UART2_TX", "11": "ESP_BLE_CONNECTED", "12": "ONEWIRE",
                 "2": "LED_RED", "3": "LED_GREEN", "4": "LED_BLUE", "5": "LED_YELLOW",
                 "9": "BUTTON_ARM", "10": "BUTTON_SAVE", "14": "VBAT_SENSE"})
    s.ic("U11", "Teensy41", "Teensy4.1", "pressure_trace:Teensy41", nets)
    s.d("D7", "B5819W_40V_1A", "TEENSY_VIN", "+5V_DIG", SOD123)
    s.c("C90", "10uF_16V_X7R", "TEENSY_VIN", "DGND", fp=C0805)
    s.c("C91", "100nF", "TEENSY_VIN", "DGND")
    s.flag("TEENSY_VIN")


def sheet07(d):
    s = d.sheet("07_esp32", "ESP32-S3-WROOM-1U Funk-Koprozessor")
    s.block("7.1 ESP32-S3",
            "J4 = Programmieranschluss (USB-Seriell-Adapter mit 3,3-V-Pegeln): GND, TXD0, RXD0, EN, IO0. Pin 6 ist frei - Adapter-Versorgung NICHT anschliessen.\n"
            "Antenne ueber U.FL nach aussen fuehren, ein Metallgehaeuse blockt sonst den Funk.")
    nets = {str(n): None for n in range(1, 42)}
    nets.update({"1": "DGND", "40": "DGND", "41": "DGND", "2": "+3V3", "3": "ESP_EN", "27": "ESP_IO0",
                 "36": "ESP_RXD0", "37": "ESP_TXD0", "10": "ESP_TX", "9": "ESP_RX", "4": "ESP_BLE_CONNECTED"})
    s.ic("U12", "RF_Module:ESP32-S3-WROOM-1", "ESP32-S3-WROOM-1U", "RF_Module:ESP32-S3-WROOM-1U", nets)
    s.ic("J4", "ESP_PROG_6P", "ESP_PROG", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
         {"GND": "DGND", "TXD0": "ESP_TXD0", "RXD0": "ESP_RXD0", "EN": "ESP_EN", "IO0": "ESP_IO0", "3V3": None})
    s.c("C100", "22uF_10V_X7R", "+3V3", "DGND", fp=C1206)
    s.c("C101", "1uF_16V_X7R", "+3V3", "DGND", fp=C0603)
    s.c("C102", "100nF", "+3V3", "DGND")
    s.r("R80", "10k", "+3V3", "ESP_EN")
    s.c("C103", "1uF_16V_X7R", "ESP_EN", "DGND", fp=C0603)
    s.r("R81", "10k", "+3V3", "ESP_IO0")
    s.r("R82", "1k", "ESP_TX", "UART2_RX")
    s.r("R83", "1k", "UART2_TX", "ESP_RX")


def sheet08(d):
    s = d.sheet("08_connectors", "Sensorstecker, Sternpunkt, LEDs, Taster, Testpunkte")
    s.block("8.1 Sensoranschluss und Masse-Sternpunkt",
            "J3 fuehrt per Kabel zur Binder-712-Einbaubuchse (8-polig, IP67) in der Gehaeusewand.\n"
            "1 Brueckenspeisung 4,096 V | 2 AGND | 3 SIG+ | 4 SIG- | 5 Gewehr-Erde | 6 1-Wire | 7 3,3 V Sensor | 8 DGND Sensor\n"
            "NT1/NT2 = einziger Verbindungspunkt AGND <-> DGND (GND_STAR), im Layout direkt am ADC. J6 = Kabelschirm/Gehaeuse.")
    s.ic("J3", "SENSOR_8P", "JST-XH_8p_Sensor", "Connector_JST:JST_XH_B8B-XH-A_1x08_P2.50mm_Vertical",
         {"1": "+5V_BRIDGE", "2": "AGND", "3": "SIG_P", "4": "SIG_N", "5": "GUN_GND",
          "6": "ONEWIRE_EXT", "7": "SENS_3V3", "8": "SENS_GND"})
    s.ic("J6", "CONN_1P", "Schirm", "Connector_PinHeader_2.54mm:PinHeader_1x01_P2.54mm_Vertical", {"1": "GND_STAR"})
    s.two("NT1", "Device:NetTie_2", "NetTie", "NetTie:NetTie-2_SMD_Pad0.5mm", "AGND", "GND_STAR")
    s.two("NT2", "Device:NetTie_2", "NetTie", "NetTie:NetTie-2_SMD_Pad0.5mm", "DGND", "GND_STAR")

    s.block("8.2 Status-LEDs und Taster")
    for i, (col, net) in enumerate([("rot", "LED_RED"), ("gruen", "LED_GREEN"), ("blau", "LED_BLUE"), ("gelb", "LED_YELLOW")]):
        s.r("R%d" % (90 + i), "100R" if col in ("gruen", "blau") else "330R", net, "LED%d_A" % (i + 1))
        s.led("D%d" % (10 + i), "LED_" + col, "DGND", "LED%d_A" % (i + 1), fp=LED0603)
    for i, net in enumerate(["BUTTON_ARM", "BUTTON_SAVE"]):
        s.two("SW%d" % (i + 1), "Switch:SW_Push", "Taster", "Button_Switch_SMD:SW_SPST_TL3342", net, "DGND")
        s.r("R%d" % (94 + i), "10k", "+3V3", net)
        s.c("C%d" % (110 + i), "100nF", net, "DGND")

    s.block("8.3 Testpunkte")
    for i, net in enumerate(["AGND", "DGND", "+12V_CLEAN", "-12V_CLEAN", "+5V_DIG", "+3V3", "+4V096_REF",
                             "INA_OUT", "FILTER_OUT", "+5V_A", "+3V3_A", "+12V_RAW", "-12V_RAW", "INA_REF"]):
        s.tp("TP%d" % (i + 1), net)


def build():
    d = k.Design()
    symbols(d)
    for f in (sheet01, sheet02, sheet03, sheet04, sheet05, sheet06, sheet07, sheet08):
        f(d)
    return d
