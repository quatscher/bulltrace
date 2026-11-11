"""Autorouting mit Freerouting, danach Masseflächen auf der Unterseite und Füllen.

    "C:\Program Files\KiCad\10.0\bin\python.exe" gen/route.py [Durchläufe]
"""
import os
import subprocess
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zones  # noqa: E402

ROOT = os.path.dirname(HERE)
PCB = os.path.join(ROOT, "pressure_trace", "pressure_trace.kicad_pcb")
OUT = os.path.join(ROOT, "build")
JAR = os.path.join(ROOT, "freerouting.jar")


def main():
    passes = sys.argv[1] if len(sys.argv) > 1 else "40"
    os.makedirs(OUT, exist_ok=True)
    dsn, ses = os.path.join(OUT, "board.dsn"), os.path.join(OUT, "board.ses")
    for f in (dsn, ses):
        if os.path.exists(f):
            os.remove(f)
    board = pcbnew.LoadBoard(PCB)
    if not pcbnew.ExportSpecctraDSN(board, dsn):
        raise SystemExit("DSN-Export fehlgeschlagen")
    r = subprocess.run(["java", "-jar", JAR, "-de", dsn, "-do", ses, "-mp", passes, "-mt", "1"],
                       capture_output=True, text=True, timeout=3000)
    print(r.stdout[-1500:])
    if not os.path.exists(ses):
        raise SystemExit("Freerouting hat keine SES-Datei geschrieben\n" + r.stderr[-1500:])
    if not pcbnew.ImportSpecctraSES(board, ses):
        raise SystemExit("SES-Import fehlgeschlagen")
    pcbnew.SaveBoard(PCB, board)
    import project_rules
    project_rules.main()
    print("Leiterbahnen:", len([t for t in board.GetTracks()]))


if __name__ == "__main__":
    main()
