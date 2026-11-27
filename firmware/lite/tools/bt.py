"""BullTrace Lite ueber die serielle USB-Schnittstelle bedienen.

Aufruf (Python mit pyserial, z. B. %USERPROFILE%\\.platformio\\penv\\Scripts\\python.exe):

    python bt.py COM6 status selftest            Befehle nacheinander senden, Antworten ausgeben
    python bt.py COM6 "rate 62:2" selftest:4     hinter dem Doppelpunkt: Wartezeit auf die Antwort in Sekunden (Standard 3)
    python bt.py COM6 -o schuss.csv arm:60       scharf schalten, bis zu 60 s auf den Schuss warten, Aufnahme speichern

Die Wartezeit ist eine Obergrenze fuer den Beginn der Antwort: laeuft die Ausgabe am Ende noch, wird sie zu Ende
gelesen. "arm" und "dump" enden, sobald die Aufnahme vollstaendig ist ("# ende"). Loest "arm" in der Wartezeit
nicht aus, wird das Geraet wieder entschaerft und das Skript endet mit Rueckgabewert 1.

Mit -o landen nur die Zeilen der Aufnahme (von "# bulltrace_lite" bis "# ende") in der Datei. Ohne -o gehen die
Antworten auf die Standardausgabe, Befehlsecho und Hinweise auf die Fehlerausgabe.

Die Schnittstelle wird ohne DTR/RTS geoeffnet, damit das Geraet dabei nicht neu startet.
"""
import sys
import time

import serial

QUIET_S = 0.4          # so lange darf nach Ablauf der Wartezeit nichts mehr kommen
CAPTURE_START = "# bulltrace_lite"
CAPTURE_END = "# ende"


def note(text):
    print(text, file=sys.stderr)


def parse_args(argv):
    """Liefert (port, ausgabedatei, [(befehl, wartezeit)]) oder None bei falschem Aufruf."""
    args = list(argv)
    if len(args) < 2:
        return None
    port = args.pop(0)
    outfile = None
    commands = []
    while args:
        a = args.pop(0)
        if a == "-o":
            if not args:
                return None
            outfile = args.pop(0)
            continue
        cmd, sep, wait = a.partition(":")
        cmd = cmd.strip()
        try:
            seconds = float(wait) if sep else 3.0
        except ValueError:
            note("Wartezeit ist keine Zahl: %r" % a)
            return None
        if not cmd or seconds <= 0:
            note("Befehl oder Wartezeit ungueltig: %r" % a)
            return None
        commands.append((cmd, seconds))
    return (port, outfile, commands) if commands else None


def read_reply(s, seconds, end_marker=None):
    """Liest bis zur Endemarke, sonst bis die Wartezeit um ist und die Leitung kurz ruhig war."""
    deadline = time.time() + seconds
    buf = b""
    last_data = time.time()
    marker = end_marker.encode() if end_marker else None
    while True:
        d = s.read(4096)
        now = time.time()
        if d:
            buf += d
            last_data = now
            if marker and marker in buf and buf.rstrip().endswith(marker):
                break
        if now >= deadline and now - last_data >= QUIET_S:
            # eine laufende Aufnahme wird zu Ende gelesen, auch wenn die Wartezeit um ist
            break
    return buf.decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n")


def captures(text):
    """Zeilen aller vollstaendigen Aufnahmen im Text."""
    out, inside, block = [], False, []
    for line in text.split("\n"):
        if line.startswith(CAPTURE_START):
            inside, block = True, []
        if inside:
            block.append(line)
            if line.startswith(CAPTURE_END):
                out.extend(block)
                inside = False
    return out


def main():
    parsed = parse_args(sys.argv[1:])
    if not parsed:
        print(__doc__)
        return 2
    port, outfile, commands = parsed
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    s = serial.Serial()
    s.port, s.baudrate, s.timeout = port, 115200, 0.1
    s.dtr = False
    s.rts = False
    s.open()

    result = 0
    saved = []
    pending = read_reply(s, 0.3)
    if pending.strip():
        note("[noch in der Leitung]\n" + pending.rstrip("\n"))
    for cmd, seconds in commands:
        word = cmd.split()[0]
        s.write((cmd + "\n").encode())
        s.flush()
        note(">>> " + cmd)
        text = read_reply(s, seconds, CAPTURE_END if word in ("arm", "dump") else None)
        if word == "arm" and CAPTURE_START not in text:
            s.write(b"disarm\n")
            s.flush()
            text += read_reply(s, 1.0)
            note("keine Ausloesung innerhalb von %g s - wieder entschaerft" % seconds)
            result = 1
        elif word in ("arm", "dump") and CAPTURE_START in text and CAPTURE_END not in text:
            note("Aufnahme unvollstaendig (kein '# ende')")
            result = 1
        saved.extend(captures(text))
        if outfile is None:
            sys.stdout.write(text)
            if text and not text.endswith("\n"):
                sys.stdout.write("\n")
    s.close()

    if outfile is not None:
        if saved:
            with open(outfile, "w", encoding="utf-8", newline="\n") as f:
                f.write("\n".join(saved) + "\n")
            note("%d Zeilen nach %s geschrieben" % (len(saved), outfile))
        else:
            note("keine vollstaendige Aufnahme - %s nicht geschrieben" % outfile)
            result = 1
    return result


if __name__ == "__main__":
    sys.exit(main())
