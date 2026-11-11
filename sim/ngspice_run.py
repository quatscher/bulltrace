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
    ng.ngSpice_Command(("source " + path).encode())
    return lines


if __name__ == "__main__":
    run(sys.argv[1])
