"""Führt eine ngspice-Netzliste mit der von KiCad mitgelieferten ngspice.dll aus.

    "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" sim/ngspice_run.py sim/datei.cir

Die Netzliste steuert sich selbst über einen .control-Block (run, wrdata ..., quit).
Ausgaben von ngspice werden auf der Konsole mitgeschrieben.
"""
import ctypes
import os
import sys

KICAD_BIN = r"C:\Program Files\KiCad\10.0\bin"


def run(netlist):
    os.add_dll_directory(KICAD_BIN)
    ng = ctypes.CDLL(os.path.join(KICAD_BIN, "ngspice.dll"))
    lines = []

    @ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    def on_print(msg, ident, user):
        text = msg.decode("utf-8", "replace")
        lines.append(text)
        print(text)
        return 0

    @ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    def on_stat(msg, ident, user):
        return 0

    @ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
    def on_exit(status, immediate, quit_, ident, user):
        return 0

    ng.ngSpice_Init(on_print, on_stat, on_exit, None, None, None, None)
    ng.ngSpice_Command.argtypes = [ctypes.c_char_p]
    path = os.path.abspath(netlist).replace("\\", "/")
    os.chdir(os.path.dirname(os.path.abspath(netlist)))
    # XSPICE-Codemodelle laden (u. a. der Schalter, in den ngspice die PSpice-VSWITCH-Modelle uebersetzt).
    # ngspice vertraegt im Pfad keine Leerzeichen, deshalb werden die Dateien neben die Modelle kopiert.
    import shutil
    cm_src = os.path.join(os.path.dirname(KICAD_BIN), "lib", "ngspice")
    cm_dst = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "cm")
    os.makedirs(cm_dst, exist_ok=True)
    for cm in sorted(os.listdir(cm_src)):
        if cm.endswith(".cm"):
            if not os.path.exists(os.path.join(cm_dst, cm)):
                shutil.copy(os.path.join(cm_src, cm), cm_dst)
            ng.ngSpice_Command(("codemodel " + os.path.join(cm_dst, cm).replace(os.sep, "/")).encode())
    ng.ngSpice_Command(b"set ngbehavior=psa")   # TI-Modelle sind im PSpice-Dialekt geschrieben
    ng.ngSpice_Command(("source " + path).encode())
    return lines


if __name__ == "__main__":
    run(sys.argv[1])
