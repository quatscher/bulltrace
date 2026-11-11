r"""Autorouting mit Freerouting, danach Masseflächen auf der Unterseite und Füllen.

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


def unconnected(board):
    zones.fill(board)
    board.BuildConnectivity()
    return board.GetConnectivity().GetUnconnectedCount(False)


def main():
    passes = sys.argv[1] if len(sys.argv) > 1 else "40"
    os.makedirs(OUT, exist_ok=True)
    dsn, ses = os.path.join(OUT, "board.dsn"), os.path.join(OUT, "board.ses")
    import project_rules
    project_rules.main(route=True)
    board = pcbnew.LoadBoard(PCB)
    # Der Router arbeitet nicht deterministisch und lässt gelegentlich eine Verbindung aus.
    # Dann wird auf dem bereits gerouteten Stand weitergeroutet (bis zu drei Nachläufe).
    for attempt in range(4):
        for f in (dsn, ses):
            if os.path.exists(f):
                os.remove(f)
        if not pcbnew.ExportSpecctraDSN(board, dsn):
            raise SystemExit("DSN-Export fehlgeschlagen")
        try:
            # Nachläufe bekommen ein kurzes Zeitlimit: Freerouting bleibt beim erneuten Einlesen gelegentlich
            # mit "The normalization of net ... failed" hängen.
            r = subprocess.run(["java", "-jar", JAR, "-de", dsn, "-do", ses, "-mp", passes if attempt == 0 else "10", "-mt", "1"],
                               capture_output=True, text=True, timeout=3000 if attempt == 0 else 180)
        except subprocess.TimeoutExpired:
            print("Durchlauf", attempt + 1, "- Zeitlimit, Freerouting abgebrochen; es bleibt beim vorigen Stand")
            break
        if not os.path.exists(ses):
            raise SystemExit("Freerouting hat keine SES-Datei geschrieben: " + r.stderr[-1500:])
        if not pcbnew.ImportSpecctraSES(board, ses):
            raise SystemExit("SES-Import fehlgeschlagen")
        n = unconnected(board)
        print("Durchlauf", attempt + 1, "- offene Verbindungen:", n)
        pcbnew.SaveBoard(PCB, board)      # Zwischenstand sichern
        if n == 0:
            break
    pcbnew.SaveBoard(PCB, board)
    project_rules.main()
    print("Leiterbahnen:", len([t for t in board.GetTracks()]))


if __name__ == "__main__":
    main()
