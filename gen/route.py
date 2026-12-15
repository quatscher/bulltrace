"""Autorouting mit Freerouting; routet nach, solange Verbindungen offen bleiben.

Aufruf über das Platinenskript:  gen/pcb_lite.py route [Durchläufe]
"""
import os
import subprocess
import sys

import pcbnew

import project_rules
import zones

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = None      # Platinendatei, setzt das Platinenskript
OUT = None      # Ordner für die Zwischendateien (DSN, SES), setzt das Platinenskript
JAR = os.path.join(ROOT, "freerouting.jar")


def unconnected(board):
    zones.fill(board)
    board.BuildConnectivity()
    return board.GetConnectivity().GetUnconnectedCount(False)


def main():
    passes = sys.argv[1] if len(sys.argv) > 1 else "40"
    os.makedirs(OUT, exist_ok=True)
    dsn, ses = os.path.join(OUT, "board.dsn"), os.path.join(OUT, "board.ses")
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

