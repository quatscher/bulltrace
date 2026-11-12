"""Schreibt JLCPCB-taugliche Design-Regeln und Netzklassen in pressure_trace.kicad_pro."""
import copy
import json
import os

PRO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pressure_trace", "pressure_trace.kicad_pro")

HIGH = ["+VBAT", "BAT_RAW", "+VSYS"]                                  # bis ca. 3 A
MEDIUM = ["+5V_DIG", "+3V3", "+VBUS", "TEENSY_VIN"]        # bis ca. 1 A
SEVERITIES = {}     # zusaetzliche Regel-Einstufungen einer Platine (pcb_lite.py)
POWER = ["CHG_VCC", "+3V3_ADC", "BST_SW",   # CHG_VCC: Hauptstrom laeuft ueber die Kupferflaeche R3-C1-U1
         "PN_INP", "PN_OUTN",
         "+12V_RAW", "-12V_RAW", "LDO_P_IN", "LDO_N_IN", "+12V_CLEAN", "-12V_CLEAN", "TEENSY_VIN",
         "AGND", "DGND", "GND_STAR", "+5V_A", "+3V3_A", "+5V_BRIDGE", "+4V096_REF"]


def main(route=False):
    """route=True: etwas groesserer Abstand nur fuer den Autorouter (faengt dessen Rundungsfehler ab)."""
    with open(PRO, encoding="utf-8") as fh:
        d = json.load(fh)
    r = d["board"]["design_settings"]["rules"]
    r.update({"min_clearance": 0.127, "min_track_width": 0.15, "min_through_hole_diameter": 0.2,
              "min_via_diameter": 0.45, "min_via_annular_width": 0.1, "min_copper_edge_clearance": 0.3,
              "min_hole_clearance": 0.2, "min_hole_to_hole": 0.25})
    # Bestückungsdruck über Pads schneidet der Fertiger frei; Überlappungen von Beschriftung werden gemeldet
    sev = d["board"]["design_settings"].setdefault("rule_severities", {})
    sev.update({"silk_overlap": "warning", "silk_over_copper": "ignore", "silk_edge_clearance": "warning"})
    sev.update(SEVERITIES)
    ns = d["net_settings"]
    default = ns["classes"][0]
    default.update({"clearance": 0.165 if route else 0.15, "track_width": 0.2, "via_diameter": 0.6, "via_drill": 0.3})
    power = copy.deepcopy(default)
    power.update({"name": "Power", "track_width": 0.3, "via_diameter": 0.6, "via_drill": 0.3, "priority": 0})
    high = copy.deepcopy(power)
    high.update({"name": "HighCurrent", "track_width": 1.0, "via_diameter": 0.8, "via_drill": 0.4})
    medium = copy.deepcopy(power)
    medium.update({"name": "Medium", "track_width": 0.5, "via_diameter": 0.8, "via_drill": 0.4})
    ns["classes"] = [default, power, medium, high]
    ns["netclass_patterns"] = ([{"netclass": "Power", "pattern": n} for n in POWER]
                               + [{"netclass": "Medium", "pattern": n} for n in MEDIUM]
                               + [{"netclass": "HighCurrent", "pattern": n} for n in HIGH])
    with open(PRO, "w", encoding="utf-8") as fh:
        json.dump(d, fh, indent=2)
    print("Regeln geschrieben")


if __name__ == "__main__":
    main()
