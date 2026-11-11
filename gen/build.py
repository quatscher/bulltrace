"""Erzeugt den kompletten Schaltplan neu und prüft ihn.

    python gen/build.py            -> schreibt nach pressure_trace/, exportiert Netzliste, ERC, BOM
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design  # noqa: E402
import footprints  # noqa: E402
import kigen  # noqa: E402

PROJECT_DIR = os.path.join(os.path.dirname(HERE), "pressure_trace")
OUT = os.path.join(os.path.dirname(HERE), "build")
CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"


def main():
    os.makedirs(OUT, exist_ok=True)
    d = design.build()
    footprints.write_all(PROJECT_DIR)
    kigen.write(d, PROJECT_DIR)
    root = os.path.join(PROJECT_DIR, "pressure_trace.kicad_sch")

    print("== Footprint-Prüfung (Pins <-> Pads)")
    for p in kigen.check_footprints(d, PROJECT_DIR) or ["ok"]:
        print("  ", p)

    net = os.path.join(OUT, "netlist.net")
    subprocess.run([CLI, "sch", "export", "netlist", root, "--output", net], check=True, capture_output=True)
    print("== Netzlisten-Vergleich Entwurf <-> KiCad")
    for p in kigen.compare_netlist(d, net) or ["ok"]:
        print("  ", p)

    print("== Netze mit nur einem Anschluss")
    single = [n + ": " + v[0] for n, v in sorted(d.netlist().items()) if len(v) < 2]
    for p in single or ["keine"]:
        print("  ", p)

    rpt = os.path.join(OUT, "erc.rpt")
    subprocess.run([CLI, "sch", "erc", root, "--severity-all", "--output", rpt], check=False, capture_output=True)
    with open(rpt, encoding="utf-8") as fh:
        txt = fh.read()
    print("== ERC")
    print(txt[txt.find("***** Sheet"):])

    subprocess.run([CLI, "sch", "export", "bom", root, "--fields", "Reference,Value,Footprint,${QUANTITY}",
                    "--group-by", "Value,Footprint", "--output", os.path.join(os.path.dirname(HERE), "bom", "pressure_trace.csv")],
                   check=False, capture_output=True)
    subprocess.run([CLI, "sch", "export", "pdf", root, "--output", os.path.join(OUT, "pressure_trace.pdf")],
                   check=False, capture_output=True)
    print("Bauteile:", sum(1 for r in d.refs if not r.startswith("#")))


if __name__ == "__main__":
    main()
