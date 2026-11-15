"""Bestellunterlagen der Testplatine BullTrace Lite für JLCPCB.

    python gen/jlc_lite.py        (vorher: Platine fertig, DRC sauber)

Ausgabe in build/lite/:
    bulltrace_lite_gerber.zip   Fertigungsdaten (Gerber + Bohrdatei)
    jlcpcb_bom.csv              Stückliste mit Bestellnummern
    jlcpcb_cpl.csv              Bestückungsdatei (Positionen und Drehwinkel)

Alle Bauteile sind SMD und werden von JLCPCB bestückt; von Hand wird nichts gelötet.
"""
import csv
import glob
import math
import os
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kigen  # noqa: E402

kigen.PROJECT = "bulltrace_lite"
kigen.ROOT_UUID = kigen.uid("root", "bulltrace_lite")
import design_lite  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "build", "lite")
PCB = os.path.join(ROOT, "lite", "bulltrace_lite.kicad_pcb")
CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
LAYERS = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"

# Bestellnummern (LCSC), am 12.11.2026 in der Bestückungs-Teilesuche von JLCPCB mit Lagerbestand geprüft.
# Schlüssel ist der Wert im Schaltplan; "basic" = ohne Rüstgebühr.
LCSC = {
    "ADS131M04IPWR": "C2862562",           # TI, TSSOP-20, Bestand 515
    "ESP32-S3-WROOM-1-N16R8": "C2913202",
    "ME6211C33M5G": "C82942",
    "LP5907MFX-3.0": "C475492",            # TI LP5907MFX-3.0/NOPB
    "TP4056": "C16581",
    "USBLC6-2SC6": "C7519",                # STMicroelectronics (Original)
    "AO3401A": "C15127",                   # basic
    "2N7002": "C8545",                     # basic
    "BAV199": "C145516",                   # onsemi BAV199LT1G
    "MSK12C02": "C431540",
    "USB_C_16P": "C165948",                # HRO TYPE-C-31-M-12
    "JST-PH_Akku": "C295747",              # JST S2B-PH-SM4-TB
    "Messstreifen_1": "C265101",           # JST S3B-PH-SM4-TB
    "Messstreifen_2": "C265101",
    "Piezofolie": "C265101",
    "TLV9061IDBVR": "C398358",             # TI, SOT-23-5 (gleicher EasyEDA-Footprint wie LP5907), geprüft 15.11.2026
    "BOOT": "C2886897", "RESET": "C2886897", "Taster": "C2886897",   # E-Switch TL3342F450QG (passt exakt zum Footprint)
    "LED_rot": "C2286", "LED_rot_Laden": "C2286",                    # KT-0603R, basic
    "LED_gruen": "C12624", "LED_gruen_Voll": "C12624",               # KT-0603G
    # Widerstände 0402, 1 %
    "100k": "C25741", "100k_1%": "C25741", "10k": "C25744", "1M": "C26083", "1k": "C11702",
    "330R": "C25104", "33R": "C25105", "5k1": "C25905", "3k0_1%": "C25784", "22k": "C25768", "100R": "C25076",
    "10M": "C7250",                        # 0603, basic
    # Präzisionswiderstände 0,1 % 25 ppm/K (Dünnfilm)
    "348R_0.1%": "C706237",                # Yageo RT0805BRD07348RL
    "100k_0.1%": "C335088", "110R_0.1%": "C705717", "220R_0.1%": "C861232",
    "200R_0.1%": "C861216", "1k0_0.1%": "C110776", "3k0_0.1%": "C136963",
    # Kondensatoren
    "100nF_C0G": "C170182",                # Walsin 1206N104J500CT, 1206, Rückkopplung des Ladungsverstärkers
    "100nF": "C1525", "220nF": "C16772", "470pF_C0G": "C76971", "4n7_C0G": "C85980",
    "1uF_16V": "C15849", "2u2_16V": "C23630", "10uF_16V": "C15850", "22uF_10V": "C45783",
}

# Drehwinkel-Korrektur KiCad -> JLCPCB (Grad, wird addiert); der erste passende Eintrag gilt.
# Am 12.11.2026 für jedes Bauteil aus dem EasyEDA/LCSC-Footprint der bestellten Nummer abgeleitet
# (Pad-Lagen bei 0 Grad gegen den KiCad-Footprint verglichen). Nicht am Aufbau bestätigt:
# bei der Bestellung "Confirm Parts Placement" wählen und die Vorschau von JLCPCB kontrollieren.
ROTATION = [("SOT-23-5", 270), ("SOT-23-6", 270), ("SOT-23", 180), ("TSSOP-", 270), ("SOIC-", 270),
            ("ESP32-", 0), ("JST_PH_S2B", 0), ("JST_PH_S3B", 180)]
# Mittelpunkt des JLCPCB-Bauteils relativ zum KiCad-Ankerpunkt, im ungedrehten Footprint (mm, Y nach unten)
OFFSET = [("ESP32-S3-WROOM-1", (0.0, 3.63)), ("USB_C_Receptacle_HRO_TYPE-C-31-M-12", (0.0, -1.40)),
          ("SW_SPDT_Shouhan_MSK12C02", (0.0, -0.55))]


def key(r):
    head = r.rstrip("0123456789")
    return head, int(r[len(head):] or 0)


def main():
    d = design_lite.build()
    parts = {ref: part for ref, (sheet, part) in d.refs.items()
             if not ref.startswith(("#", "TP")) and not part.dnp}
    missing = sorted({p.value for p in parts.values() if p.value not in LCSC})
    if missing:
        sys.exit("Ohne Bestellnummer: " + ", ".join(missing))

    gerber = os.path.join(OUT, "gerber")
    os.makedirs(gerber, exist_ok=True)
    for f in glob.glob(os.path.join(gerber, "*")):
        os.remove(f)
    subprocess.run([CLI, "pcb", "export", "gerbers", PCB, "--output", gerber, "--layers", LAYERS,
                    "--subtract-soldermask"], check=True, capture_output=True)
    subprocess.run([CLI, "pcb", "export", "drill", PCB, "--output", gerber + os.sep, "--format", "excellon",
                    "--excellon-units", "mm", "--excellon-separate-th"],
                   check=True, capture_output=True)
    zpath = os.path.join(OUT, "bulltrace_lite_gerber.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(glob.glob(os.path.join(gerber, "*"))):
            z.write(f, os.path.basename(f))

    groups = {}
    for ref, part in parts.items():
        groups.setdefault((LCSC[part.value], part.fp.split(":")[1]), []).append(ref)
    with open(os.path.join(OUT, "jlcpcb_bom.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (lcsc, fp), refs in sorted(groups.items(), key=lambda kv: key(sorted(kv[1], key=key)[0])):
            refs.sort(key=key)
            w.writerow([parts[refs[0]].value, ",".join(refs), fp, lcsc])

    pos = os.path.join(OUT, "positions.csv")
    subprocess.run([CLI, "pcb", "export", "pos", PCB, "--output", pos, "--format", "csv", "--units", "mm",
                    "--side", "both"], check=True, capture_output=True)
    placed = set()
    with open(pos, encoding="utf-8") as fh, \
            open(os.path.join(OUT, "jlcpcb_cpl.csv"), "w", newline="", encoding="utf-8") as out:
        w = csv.writer(out)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for row in csv.DictReader(fh):
            ref = row["Ref"]
            if ref not in parts:
                continue
            placed.add(ref)
            fp = parts[ref].fp.split(":")[1]
            rot = float(row["Rot"]) + next((a for pre, a in ROTATION if fp.startswith(pre)), 0)
            phi = math.radians(float(row["Rot"]))
            tx, ty = next((o for pre, o in OFFSET if fp.startswith(pre)), (0.0, 0.0))
            x = float(row["PosX"]) + tx * math.cos(phi) + ty * math.sin(phi)
            y = float(row["PosY"]) - (-tx * math.sin(phi) + ty * math.cos(phi))
            w.writerow([ref, "%.4fmm" % x, "%.4fmm" % y, "Top" if row["Side"] == "top" else "Bottom",
                        "%g" % (rot % 360)])
    print("Stücklistenzeilen:", len(groups), "| Bauteile:", len(parts), "| Gerber:", os.path.relpath(zpath, ROOT))
    if set(parts) != placed:
        print("ABWEICHUNG Stückliste/Bestückung:", sorted(set(parts) ^ placed))


if __name__ == "__main__":
    main()
