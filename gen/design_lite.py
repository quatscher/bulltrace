"""BullTrace Lite – vereinfachte Testplatine (Quelle der Wahrheit).

Zwei Messkanäle (Patronenlager, Mündung), Brücken-Wandler-Chip mit eingebautem Verstärker,
nur ein ESP32-S3 mit USB-C. Aufruf:  python gen/build_lite.py

Pinbelegungen: KiCad-Standardbibliothek bzw. Hersteller-Datenblatt (siehe Kommentare).
"""
import kigen as k

R0402 = "Resistor_SMD:R_0402_1005Metric"
R0603 = "Resistor_SMD:R_0603_1608Metric"
R0805 = "Resistor_SMD:R_0805_2012Metric"
C0402 = "Capacitor_SMD:C_0402_1005Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SOT235 = "Package_TO_SOT_SMD:SOT-23-5"
LED0603 = "LED_SMD:LED_0603_1608Metric"
PH2 = "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal"
PH3 = "Connector_JST:JST_PH_S3B-PH-SM4-TB_1x03-1MP_P2.00mm_Horizontal"

PI, PA, NC = "power_in", "passive", "no_connect"


def symbols(d):
    d.symbol("TP4056", [("4", "VCC", PI), ("8", "CE", PA), ("1", "TEMP", PA), ("2", "PROG", PA)],
             [("5", "BAT", PA), ("7", "~{CHRG}", PA), ("6", "~{STDBY}", PA), ("3", "GND", PI), ("9", "EP", PI)])
    d.symbol("PMOS_GSD", [("1", "G", PA)], [("3", "D", PA), ("2", "S", PA)], ref="Q")
    d.symbol("NMOS_GSD", [("1", "G", PA)], [("3", "D", PA), ("2", "S", PA)], ref="Q")
    # SOT-23-5-Regler mit gleicher Belegung (KiCad-Bibliothek: ME6211C33M5, LP5907MFX): 1 IN, 2 GND, 3 EN, 4 NC, 5 OUT
    d.symbol("LDO_SOT235", [("1", "IN", PI), ("3", "EN", PA), ("2", "GND", PI)], [("5", "OUT", PA), ("4", "NC", NC)])
    # USBLC6-2SC6 (KiCad-Bibliothek Power_Protection): 1/6 = Leitung 1, 3/4 = Leitung 2, 2 GND, 5 VBUS
    d.symbol("USBLC6-2", [("1", "IO1", PA), ("3", "IO2", PA), ("2", "GND", PI)], [("6", "IO1", PA), ("4", "IO2", PA), ("5", "VBUS", PA)])
    d.symbol("SW_SPDT_SH", [("2", "COM", PA)], [("1", "A", PA), ("3", "B", PA), ("SH", "SHELL", PA)], ref="SW")
    d.symbol("CONN_2P_MP", [], [("1", "1", PA), ("2", "2", PA), ("MP", "MP", PA)], ref="J")
    d.symbol("GAUGE_3P", [], [("1", "EXC", PA), ("2", "SIG", PA), ("3", "SHIELD", PA), ("MP", "MP", PA)], ref="J")


def sheet_power(d):
    s = d.sheet("L1_power", "Versorgung: USB-C, Lader, LiPo, 3,3 V digital, 3,0 V analog")
    s.block("1.1 USB-C (Strom, Programmieren, Daten) und LiPo-Lader",
            "CC1/CC2 je 5,1 k nach Masse. D+/D- gehen direkt an den ESP32-S3 (eingebautes USB), U1 schuetzt vor Entladungen.\n"
            "TP4056: 3k0 -> ca. 400 mA Ladestrom (fuer Akkus ab ca. 800 mAh). Akku mit eigener Schutzschaltung verwenden.\n"
            "Q1 = Verpolschutz. SW1 = Ein/Aus: schaltet nur die Freigabe der Regler (der Schalter vertraegt nur 50 mA), Ruhestrom aus < 2 uA.\n"
            "Akku ist Pflicht: ohne Akku laeuft das Geraet am USB nicht stabil. Zum Laden ausschalten. NIE USB anstecken, wenn der Akku verpolt ist.")
    s.ic("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB_C_16P",
         "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
         {"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "SH": "GND",
          "A4": "+VBUS", "A9": "+VBUS", "B4": "+VBUS", "B9": "+VBUS",
          "A5": "USB_CC1", "B5": "USB_CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DN", "B7": "USB_DN",
          "A8": None, "B8": None})
    s.ic("U1", "USBLC6-2", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6",
         {"1": "USB_DN", "6": "USB_DN", "3": "USB_DP", "4": "USB_DP", "2": "GND", "5": "+VBUS"})
    s.ic("U2", "TP4056", "TP4056", "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm_ThermalVias",
         {"VCC": "+VBUS", "CE": "+VBUS", "TEMP": "GND", "PROG": "CHG_PROG", "BAT": "+VBAT",
          "~{CHRG}": "CHG_LED_R", "~{STDBY}": "CHG_LED_G", "GND": "GND", "EP": "GND"})
    s.ic("Q1", "PMOS_GSD", "AO3401A", SOT23, {"G": "GND", "D": "BAT_RAW", "S": "+VBAT"})
    s.ic("J2", "CONN_2P_MP", "JST-PH_Akku", PH2, {"1": "BAT_RAW", "2": "GND", "MP": "GND"})
    s.ic("SW1", "SW_SPDT_SH", "MSK12C02", "Button_Switch_SMD:SW_SPDT_Shouhan_MSK12C02",
         {"COM": "EN_SYS", "A": "+VBAT", "B": "GND", "SHELL": "GND"})
    s.r("R8", "1M", "EN_SYS", "GND")
    s.r("R1", "5k1", "USB_CC1", "GND")
    s.r("R2", "5k1", "USB_CC2", "GND")
    s.c("C1", "10uF_16V", "+VBUS", "GND", fp=C0805)
    s.r("R3", "3k0_1%", "CHG_PROG", "GND")
    s.c("C2", "10uF_16V", "+VBAT", "GND", fp=C0805)
    s.r("R4", "1k", "+VBUS", "CHG_LED_RA")
    s.led("D1", "LED_rot_Laden", "CHG_LED_R", "CHG_LED_RA", fp=LED0603)
    s.r("R5", "1k", "+VBUS", "CHG_LED_GA")
    s.led("D2", "LED_gruen_Voll", "CHG_LED_G", "CHG_LED_GA", fp=LED0603)
    s.flag("+VBUS"); s.flag("+VBAT"); s.flag("BAT_RAW"); s.flag("GND")

    s.block("1.2 Regler: 3,3 V fuer den ESP32, 3,0 V rauscharm fuer Bruecken und Wandler",
            "U3 ME6211C33 (500 mA). U4 LP5907-3.0 (rauscharm, 250 mA) speist NUR Bruecken und Analogteil des Wandlers.\n"
            "U4 wird vom ESP32 eingeschaltet (ANA_EN): Bruecken und Wandler ziehen ca. 15 mA nur waehrend der Messung.\n"
            "Unter ca. 3,6 V Akkuspannung reicht U3 fuer Funk-Sendespitzen nicht mehr: Firmware schaltet den Funk dann nicht ein.\n"
            "3,0 V statt 3,3 V: bleibt auch bei fast leerem Akku (3,3 V) noch geregelt.\n"
            "R6/R7: halbe Akkuspannung an den ESP32 (Ladezustand).")
    s.ic("U3", "LDO_SOT235", "ME6211C33M5G", SOT235, {"IN": "+VBAT", "EN": "EN_SYS", "GND": "GND", "OUT": "+3V3", "NC": None})
    s.ic("U4", "LDO_SOT235", "LP5907MFX-3.0", SOT235, {"IN": "+VBAT", "EN": "ANA_EN", "GND": "GND", "OUT": "+3V0_A", "NC": None})
    s.r("R9", "100k", "ANA_EN", "GND")
    s.c("C3", "10uF_16V", "+VBAT", "GND", fp=C0805)
    s.c("C4", "1uF_16V", "+VBAT", "GND", fp=C0603)
    s.c("C5", "10uF_16V", "+3V3", "GND", fp=C0805)
    s.c("C6", "1uF_16V", "+3V3", "GND", fp=C0603)
    s.c("C7", "1uF_16V", "+VBAT", "GND", fp=C0603)
    s.c("C8", "2u2_16V", "+3V0_A", "GND", fp=C0603)
    s.r("R6", "100k_1%", "EN_SYS", "VBAT_SENSE")
    s.r("R7", "100k_1%", "VBAT_SENSE", "GND")
    s.c("C9", "100nF", "VBAT_SENSE", "GND")
    s.flag("+3V3"); s.flag("+3V0_A")


def sheet_mcu(d):
    s = d.sheet("L2_mcu", "ESP32-S3: Steuerung, USB, Funk, Bedienung")
    s.block("2.1 ESP32-S3-WROOM-1 (N16R8, Leiterplattenantenne)",
            "USB direkt am Modul (IO19 = D-, IO20 = D+): Programmieren und Datenabruf ohne Adapter.\n"
            "SW2 = BOOT (IO0), SW3 = RESET (EN), SW4 = Bedientaster. SPI zum Wandler auf IO10-IO13.\n"
            "IO35-IO37 sind beim N16R8 intern belegt und bleiben frei. LAYOUT: Antennenbereich des Moduls ueber den Platinenrand oder kupferfrei.")
    nets = {str(n): None for n in range(1, 42)}
    nets.update({"1": "GND", "40": "GND", "41": "GND", "2": "+3V3", "3": "ESP_EN", "27": "ESP_IO0",
                 "13": "USB_DN", "14": "USB_DP",
                 "18": "ADC_CS", "19": "ADC_MOSI", "20": "ADC_SCK", "21": "ADC_MISO", "22": "ADC_DRDY",
                 "17": "ADC_CLK", "12": "ADC_RST",
                 "4": "CAL1", "5": "CAL2", "6": "LED_A", "7": "LED_B", "8": "BUTTON", "39": "VBAT_SENSE", "9": "ANA_EN"})
    s.ic("U5", "RF_Module:ESP32-S3-WROOM-1", "ESP32-S3-WROOM-1-N16R8", "RF_Module:ESP32-S3-WROOM-1", nets)
    s.c("C10", "22uF_10V", "+3V3", "GND", fp=C0805)
    s.c("C11", "100nF", "+3V3", "GND")
    s.r("R10", "10k", "+3V3", "ESP_EN")
    s.c("C12", "1uF_16V", "ESP_EN", "GND", fp=C0603)
    s.r("R11", "10k", "+3V3", "ESP_IO0")
    s.two("SW2", "Switch:SW_Push", "BOOT", "Button_Switch_SMD:SW_SPST_TL3342", "ESP_IO0", "GND")
    s.two("SW3", "Switch:SW_Push", "RESET", "Button_Switch_SMD:SW_SPST_TL3342", "ESP_EN", "GND")
    s.two("SW4", "Switch:SW_Push", "Taster", "Button_Switch_SMD:SW_SPST_TL3342", "BUTTON", "GND")
    s.r("R12", "10k", "+3V3", "BUTTON")
    # gruene LED: Flussspannung 2,6-3,1 V (KT-0603G), an 3,3 V bleiben nur 0,2-0,7 V fuer den Widerstand
    s.r("R13", "100R", "LED_A", "LED_A_A")
    s.led("D3", "LED_gruen", "GND", "LED_A_A", fp=LED0603)
    s.r("R14", "330R", "LED_B", "LED_B_A")
    s.led("D4", "LED_rot", "GND", "LED_B_A", fp=LED0603)


def bridge(s, n, exc):
    """Viertelbruecke Kanal n: Messstreifen extern (EXC -> SIG+), Ergaenzung und Kalibriersprung auf der Platine."""
    p, m = "SIG%d_P" % n, "SIG%d_N" % n
    s.ic("J%d" % (2 + n), "GAUGE_3P", "Messstreifen_%d" % n, PH3, {"EXC": exc, "SIG": p, "SHIELD": "GND", "MP": "GND"})
    s.r("R%d0" % (n + 1), "348R_0.1%", p, "GND", fp=R0805)
    s.r("R%d1" % (n + 1), "348R_0.1%", exc, m, fp=R0805)
    s.r("R%d2" % (n + 1), "348R_0.1%", m, "GND", fp=R0805)
    # 348 Ohm statt 350 Ohm: 350 Ohm mit 0,1 % ist bei JLCPCB nicht lieferbar. Folge: fester Versatz von -0,14 % der
    # Brueckenspannung (ca. -2,7 mV, Bereich des Wandlers +/-37 mV), den die Firmware als Ruhepegel abzieht.
    # Kalibriersprung: 100k parallel zum unteren Brueckenwiderstand -> definierte Verstimmung von 0,087 % der Speisung
    s.r("R%d3" % (n + 1), "100k_0.1%", p, "CAL%d_D" % n, fp=R0603)
    s.ic("Q%d" % (n + 1), "NMOS_GSD", "2N7002", SOT23, {"G": "CAL%d" % n, "D": "CAL%d_D" % n, "S": "GND"})
    s.r("R%d4" % (n + 1), "100k", "CAL%d" % n, "GND")
    return p, m


def build():
    d = k.Design()
    symbols(d)
    sheet_power(d)
    sheet_mcu(d)
    import design_lite_adc
    design_lite_adc.sheet_frontend(d, bridge)
    return d
