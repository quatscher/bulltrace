"""Erzeugt Stückliste und Bestückungsdatei im JLCPCB-Upload-Format.

    python gen/jlc.py        (vorher: Platine fertig, siehe README.md)

Ausgabe: build/jlcpcb_bom.csv, build/jlcpcb_cpl.csv
Nur SMD-Bauteile; Teensy, Stiftleisten und JST-Stecker werden von Hand bestückt.
"""
import csv
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "build")
PCB = os.path.join(ROOT, "pressure_trace", "pressure_trace.kicad_pcb")
CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"

# LCSC-Nummern, die am 11.11.2026 in der JLCPCB-Teilesuche mit Lagerbestand gefunden wurden.
# Alles andere muss beim Hochladen in JLCPCB zugeordnet werden (ggf. "Global Sourcing").
LCSC = {
    "TPS61088RHLR": "C87357",
    "TP4056": "C16581",
    "AMS1117-3.3": "C6186",
    "B5819W_40V_1A": "C8598",
    "ESP32-S3-WROOM-1U": "C3013946",
    "BAV199": "C5184419",
}
# Bauteile, die nicht von JLCPCB bestückt werden
HAND = {"U11", "J2", "J3", "J4", "J5", "J6", "NT1", "NT2"}


def main():
    d = design.build()
    groups = {}
    for ref, (sheet, part) in d.refs.items():
        if ref.startswith("#") or ref in HAND or ref.startswith("TP") or part.dnp:
            continue
        groups.setdefault((part.value, part.fp.split(":")[1]), []).append(ref)

    def key(r):
        head = r.rstrip("0123456789")
        return head, int(r[len(head):] or 0)

    with open(os.path.join(OUT, "jlcpcb_bom.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (value, fp), refs in sorted(groups.items(), key=lambda kv: key(sorted(kv[1], key=key)[0])):
            w.writerow([value, ",".join(sorted(refs, key=key)), fp, LCSC.get(value, "")])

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
            if ref in HAND or ref.startswith(("TP", "H")) or d.refs[ref][1].dnp:
                continue
            placed.add(ref)
            w.writerow([ref, row["PosX"] + "mm", row["PosY"] + "mm", "Top" if row["Side"] == "top" else "Bottom", row["Rot"]])
    in_bom = {r for refs in groups.values() for r in refs}
    print("Stücklistenzeilen:", len(groups), "| Bauteile:", len(in_bom), "| davon mit LCSC-Nummer:",
          sum(len(r) for (v, _), r in groups.items() if v in LCSC))
    if in_bom != placed:
        print("ABWEICHUNG Stückliste/Bestückung:", sorted(in_bom ^ placed))


if __name__ == "__main__":
    main()
