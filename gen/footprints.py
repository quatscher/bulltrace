"""Erzeugt projekteigene Footprints (derzeit: Teensy 4.1) nach pressure_trace/.pretty."""
import os

from kigen import Q, dump

# Teensy 4.1, Draufsicht, USB oben. Quelle: PJRC-Pinout-Karte.
TEENSY_LEFT = ["GND", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12",
               "3V3", "24", "25", "26", "27", "28", "29", "30", "31", "32"]
TEENSY_RIGHT = ["VIN", "GND2", "3V3_2", "23", "22", "21", "20", "19", "18", "17", "16", "15", "14", "13",
                "GND3", "41", "40", "39", "38", "37", "36", "35", "34", "33"]


def _text(kind, value, y, layer):
    return ["property", Q(kind), Q(value), ["at", 0, y, 0], ["layer", Q(layer)],
            ["effects", ["font", ["size", 1, 1], ["thickness", 0.15]]]]


def _rect(x1, y1, x2, y2, layer, w):
    return ["fp_rect", ["start", x1, y1], ["end", x2, y2],
            ["stroke", ["width", w], ["type", "solid"]], ["fill", "no"], ["layer", Q(layer)]]


def teensy41():
    pitch, row = 2.54, 15.24
    y0 = -(len(TEENSY_LEFT) - 1) * pitch / 2
    fp = ["footprint", Q("Teensy41"), ["version", 20241229], ["generator", Q("bulltrace_gen")],
          ["layer", Q("F.Cu")],
          ["descr", Q("Teensy 4.1, 2x24 Stiftreihen, Raster 2.54 mm, Reihenabstand 15.24 mm, USB bei Pin GND/VIN")],
          _text("Reference", "REF**", y0 - 4.5, "F.SilkS"),
          _text("Value", "Teensy41", -y0 + 3.5, "F.Fab"),
          ["attr", "through_hole"],
          _rect(-8.89, y0 - 1.6, 8.89, -y0 + 1.6, "F.SilkS", 0.12),
          _rect(-8.89, y0 - 1.6, 8.89, -y0 + 1.6, "F.Fab", 0.1),
          _rect(-9.4, y0 - 3.2, 9.4, -y0 + 2.1, "F.CrtYd", 0.05),
          # USB-Buchse als Orientierung
          _rect(-3.8, y0 - 3.0, 3.8, y0 + 2.5, "F.SilkS", 0.12)]
    for col, names in ((-row / 2, TEENSY_LEFT), (row / 2, TEENSY_RIGHT)):
        for i, name in enumerate(names):
            shape = "rect" if name == "GND" else "oval"
            fp.append(["pad", Q(name), "thru_hole", shape, ["at", col, round(y0 + i * pitch, 3)],
                       ["size", 1.7, 1.7], ["drill", 1.0], ["layers", Q("*.Cu"), Q("*.Mask")]])
    return fp


def write_all(project_dir):
    out = os.path.join(project_dir, ".pretty")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "Teensy41.kicad_mod"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(dump(teensy41()) + "\n")
