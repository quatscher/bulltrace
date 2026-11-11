"""Erzeugt und prüft den Schaltplan der Testplatine BullTrace Lite (Ordner lite/).

    python gen/build_lite.py
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kigen  # noqa: E402

kigen.PROJECT = "bulltrace_lite"
kigen.ROOT_UUID = kigen.uid("root", "bulltrace_lite")
import design_lite  # noqa: E402

ROOT = os.path.dirname(HERE)
PROJECT_DIR = os.path.join(ROOT, "lite")
OUT = os.path.join(ROOT, "build", "lite")
CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"

SYM_TABLE = '''(sym_lib_table
  (version 7)
  (lib (name "pressure_trace_custom")(type "KiCad")(uri "${KIPRJMOD}/lib/pressure_trace_custom.kicad_sym")(options "")(descr "BullTrace Lite"))
)
'''


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(PROJECT_DIR, exist_ok=True)
    d = design_lite.build()
    kigen.write(d, PROJECT_DIR)
    with open(os.path.join(PROJECT_DIR, "sym-lib-table"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(SYM_TABLE)
    root = os.path.join(PROJECT_DIR, "bulltrace_lite.kicad_sch")

    print("== Footprint-Pruefung (Pins <-> Pads)")
    for p in kigen.check_footprints(d, PROJECT_DIR) or ["ok"]:
        print("  ", p)
    net = os.path.join(OUT, "netlist.net")
    subprocess.run([CLI, "sch", "export", "netlist", root, "--output", net], check=True, capture_output=True)
    print("== Netzlisten-Vergleich Entwurf <-> KiCad")
    for p in kigen.compare_netlist(d, net) or ["ok"]:
        print("  ", p)
    print("== Netze mit nur einem Anschluss")
    for p in [n + ": " + v[0] for n, v in sorted(d.netlist().items()) if len(v) < 2] or ["keine"]:
        print("  ", p)
    rpt = os.path.join(OUT, "erc.rpt")
    subprocess.run([CLI, "sch", "erc", root, "--severity-all", "--output", rpt], check=False, capture_output=True)
    with open(rpt, encoding="utf-8") as fh:
        txt = fh.read()
    print("== ERC")
    print("\n".join(l for l in txt[txt.find("***** Sheet"):].splitlines() if l.strip() and not l.startswith("*****")))
    subprocess.run([CLI, "sch", "export", "pdf", root, "--output", os.path.join(OUT, "bulltrace_lite.pdf")],
                   check=False, capture_output=True)
    print("Bauteile:", sum(1 for r in d.refs if not r.startswith("#")))


if __name__ == "__main__":
    main()
