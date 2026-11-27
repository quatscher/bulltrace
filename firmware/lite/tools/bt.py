"""BullTrace Lite ueber die serielle USB-Schnittstelle bedienen.

Aufruf (Python mit pyserial, z. B. %USERPROFILE%\\.platformio\\penv\\Scripts\\python.exe):

    python bt.py COM6 status selftest            Befehle nacheinander senden, Antworten ausgeben
    python bt.py COM6 "rate 62:2" selftest:4     hinter dem Doppelpunkt: Wartezeit auf die Antwort in Sekunden (Standard 3)
    python bt.py COM6 arm:30 > schuss.csv        scharf schalten und 30 s auf die Aufnahme warten

Die Schnittstelle wird ohne DTR/RTS geoeffnet, damit das Geraet dabei nicht neu startet.
"""
import sys
import time

import serial


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    s = serial.Serial()
    s.port, s.baudrate, s.timeout = sys.argv[1], 115200, 0.2
    s.dtr = False
    s.rts = False
    s.open()

    def read(seconds):
        end, buf = time.time() + seconds, b""
        while time.time() < end:
            buf += s.read(4096)
        return buf.decode("utf-8", "replace")

    pending = read(0.5)
    if pending.strip():
        print(pending, end="")
    for arg in sys.argv[2:]:
        cmd, _, wait = arg.partition(":")
        s.write((cmd + "\n").encode())
        s.flush()
        print(">>> " + cmd)
        print(read(float(wait or 3)), end="")
    s.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
