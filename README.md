**English** · [Deutsch](README.de.md)

# BullTrace

[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![License: CERN-OHL-P v2](https://img.shields.io/badge/license-CERN--OHL--P%20v2-blue)](LICENSE-HARDWARE)
![hardware: KiCad 10](https://img.shields.io/badge/hardware-KiCad%2010-informational)
![MCU: ESP32-S3](https://img.shields.io/badge/MCU-ESP32--S3-informational)

BullTrace is a pressure-trace recorder for rifle barrels. A strain gauge (350 Ω), glued across the barrel over the
chamber, measures how the barrel expands when a shot is fired; from that comes a pressure-time curve. The point is
not only peak pressure but the whole curve with its time axis and the raw data, for comparison with an
interior-ballistics calculation.

This repository holds the whole project: the board (KiCad, generated from Python scripts), the firmware for the
ESP32-S3 and BullTrace Stand, the program that runs on a laptop at the range. The board is called BullTrace Lite; it
has two channels, is built and has been used at the range, see [Status](#status). Detailed build docs are in German
for now; the range program's interface can be switched between German and English.

![BullTrace Stand, the range program: the trace of shot 19 with its key figures, next to it the arm button, the load for the next shot and the shot list with charge, velocity and peak](docs/images/range-program.png)

*The range program with shot 19 of the first range day, the earlier shots of that day faint behind it. The
screenshot was made afterwards from the saved session and shows the German interface; the program can be switched
to English.*

## What it does

- **Records every shot as a trace.** BullTrace Lite (ADS131M04 24-bit converter, ESP32-S3) samples the gauge bridge
  at 15.6, 31.25 or 62.5 kSPS. When the signal crosses a set threshold, it keeps the 20 ms before and the 60 ms after.
- **Shows the trace at once.** BullTrace Stand, the range program, is a local page for Chrome or Edge that needs
  neither installation nor internet. It talks to the board over USB, draws each trace right after the shot with
  peak, rise time, width at half height and noise, and writes every shot to a CSV file with the raw values.
- **Converts strain to pressure** from the barrel dimensions at the gauge. This conversion is not calibrated, see
  [Limits](#limits).
- **Is open and reproducible.** Schematic, board and manufacturing data are generated from Python scripts;
  firmware and range program are in this repository.

## First range day

On 4 December 2026 BullTrace Lite recorded 25 shots from a .223 Rem. The write-up is on Bullistics:
**[First range day with BullTrace: 25 pressure traces from a .223 Rem.](https://bullistics.net/guides/articles/bulltrace-first-range-day-223-rem)**

| | |
|---|---|
| ![A shooting bench with a rifle on a bipod, a white cable running from its barrel across the table, a small radar on a tripod, a laptop at the back and a tablet showing a target on the left](docs/images/range-setup.jpg) | ![3D render of the BullTrace Lite r2 board seen from above at an angle: ESP32-S3 module on the right, the converter next to it, three push buttons, and the footprints of the connectors for channel 1, channel 2 and the piezo input along the front edge](docs/images/board-lite-r2-render.jpg) |
| *The bench on the first range day. The white cable comes from the strain gauge on the barrel; at the back the laptop with the range program, next to the rifle the radar that measured the velocities, on the left a tablet with a target camera.* | *BullTrace Lite r2, a render from KiCad, not a photo. The USB-C socket, the JST connectors and the slide switch have no 3D model and show as bare pads.* |
| ![Three charts side by side of pressure in bar over time in milliseconds, one per powder charge of 22.0, 23.0 and 24.0 grains with long cartridges: small dots for every sample of the three shots, joined by faint lines, bold on top their mean trace, and a ring just above its top for the mean peak of 2990, 3330 and 4010 bar; the traces rise steeply and fall back within a millisecond, with the dots scattered around the lines](docs/images/long-cartridge-traces.png) | ![Chart of peak pressure in bar over velocity in m/s: the seven strings as points with error bars, behind them a grey line with a band for printed load data; the line runs above five of the points and below the two strongest long strings](docs/images/printed-data-check.png) |
| *Three of the four strings with long cartridges of the first range day, converted to bar, one panel per powder charge in grains. Dots: every sample of the three shots, unsmoothed, 32 µs apart. Bold: the mean of the three shots, each smoothed over 160 µs first. Ring: the mean of the three peaks, each read from the unsmoothed samples.* | *All seven strings of that day, long and short cartridges, beside printed load data that state a pressure. The line of those data sits on average 4 % above the readings, see [Limits](#limits).* |

Both charts show the measurements of that article. The article draws the smoothed traces of all seven strings; the
left chart here shows three strings with long cartridges and adds the single samples behind the lines. The dots
scatter around the lines because the measuring chain was noisy that day (about 12 µV per sample, here roughly
130 bar) and because the shots of a string differ. That was more noise than expected. On the bench the cause turned
out to be the SPI clock with which the firmware read the converter; with the firmware now in the repository the
board shows 3.7 µV there (see [lite/README.md](lite/README.md)). A range day with that firmware is still to come.
The ring sits
above the top of the bold line because smoothing flattens the top of a trace, here by 3 to 4 %. The peak of a shot
is therefore not taken from the smoothed trace: it is the top of a curve fitted to the unsmoothed samples around the
peak (see "Wie die Spitze gelesen wird" in [stand/README.md](stand/README.md)). The highest single sample would be
too high, because of the noise. The charges belong to that one rifle on that one day and are not a load
recommendation.

## Status

| Part | Folder | Status |
|---|---|---|
| **Board:** BullTrace Lite r2 (ADS131M04 + ESP32-S3, two channels, experimental input for a piezo film) | `lite/` | Built (two assembled boards from JLCPCB, delivered on 27 November 2026) and brought up. Used on the first range day on 4 December 2026, see [First range day](#first-range-day); only channel 1 carried a gauge there, channel 2 and the piezo input were not connected. So far the board has been powered from USB only; a battery has never been connected. |
| **Firmware** | `firmware/lite/` | The range day was measured with version 2026-11-28.3. The version in the repository is 2026-12-19.3-versatz: it reads the converter with a slower SPI clock (noise on channel 1 on the bench 3.7 instead of 8.9 µV at 31.25 kSPS, 6 instead of 22 µV at 62.5 kSPS), contains the trigger changed after the range day, and can sample channels 1 and 2 out of phase on one gauge (an experiment, see [lite/VERSETZTE-KANAELE.md](lite/VERSETZTE-KANAELE.md)). Tested on one board on the bench with 570 trial captures; not yet used on a range day. |
| **Range program:** BullTrace Stand | `stand/` | Used on the first range day (33 captures in one session). Load and velocity were not entered there; the pressure in bar was calculated afterwards. |

The documents in `lite/` and `stand/` were brought up to the state after the first range day on 15 December 2026;
the noise finding was added on 19 December 2026.
[lite/README.md](lite/README.md) lists under "Was geprüft ist und was nicht" (what has been tested and what has
not) what has been tested on the device. Not yet tested: channel 2 and the calibration step with a gauge on a
barrel, the piezo input with a sensor, battery operation and charging, the buttons, the trigger from the gauge as
changed after the range day, and the out-of-phase channels with a gauge.

### The earlier full design

BullTrace Lite got its name next to an earlier, larger design: INA849 bridge amplifier, filter, 16-bit ADS8866,
Teensy 4.1 and ESP32-S3. Its schematic and board were finished and checked against the datasheets, but it was never
built or measured and has no firmware. It is not being developed further at present and is no longer on `main`. It
is kept on the branch [`full-design`](https://github.com/quatscher/bulltrace/tree/full-design); the tag
`full-design-2026-12-15` marks the last state of `main` that held both.

## Where things are

| Folder | Contents |
|---|---|
| `lite/` | BullTrace Lite: schematic and board (KiCad 10), [description, checks, bring-up](lite/README.md) (German), [ordering at JLCPCB and shopping list](lite/BESTELLUNG.md) (German), [gluing on and connecting the strain gauges](lite/MESSSTREIFEN.en.md) |
| `firmware/lite/` | Firmware for BullTrace Lite (PlatformIO, Arduino-ESP32) and `tools/bt.py` for talking to the board over USB |
| `stand/` | BullTrace Stand, the [range program](stand/README.md) (German): a local page for Chrome or Edge that talks to the board over USB, shows each trace at once and writes every shot to a CSV file |
| `gen/` | Python scripts that generate schematic, board and manufacturing data |
| `docs/images/` | the pictures of this page |

## Schematic and board are generated

The KiCad files are outputs. Changes go into the description in `gen/`, then everything is generated again;
`.kicad_sch` and `.kicad_pcb` files edited by hand are overwritten on the next run. The circuit is described in
`gen/design_lite.py` and `gen/design_lite_adc.py`, the board (size, placement, net classes, silkscreen) in
`gen/pcb_lite.py`.

You need KiCad 10 (it brings its own Python and `kicad-cli`), Python 3 and, for routing, Java and Freerouting 1.9.0.
Freerouting is not in the repository: download `freerouting-1.9.0.jar` from
<https://github.com/freerouting/freerouting/releases/tag/v1.9.0> and put it into the root folder as
`freerouting.jar` (SHA-256 `9084a4888937a7f31f857ecc12aa7a37407f51160e4d2892dff9c9bb47ae3102`).

The paths below are for Windows with Git Bash; `kicad-cli` is at
`C:\Program Files\KiCad\10.0\bin\kicad-cli.exe` there.

```bash
python gen/build_lite.py                      # schematic to lite/, checks, PDF to build/lite/
KP="/c/Program Files/KiCad/10.0/bin/python.exe"
"$KP" gen/pcb_lite.py place                   # board, footprints, nets, ground plane on inner layer 1
"$KP" gen/pcb_lite.py stitch                  # vias for the ground pads (before routing)
"$KP" gen/pcb_lite.py route 30                # Freerouting, routes again if connections are left open
"$KP" gen/pcb_lite.py clean                   # remove track stubs
"$KP" gen/pcb_lite.py finish                  # copper pours, reference texts, bottom ground plane, fill
kicad-cli pcb drc lite/bulltrace_lite.kicad_pcb --severity-all --schematic-parity --output build/lite/drc.rpt
python gen/jlc_lite.py                        # Gerber archive, bill of materials and placement file to build/lite/
```

After writing, `gen/build_lite.py` checks four things: every pin of a symbol has a pad, the netlist exported by
KiCad matches the description, no net has only one connection, and the ERC reports nothing. Target for the board:
DRC without findings, nothing unconnected, schematic and board in agreement.

If only a part value changes, `gen/pcb_lite.py values` carries it over into the finished board without routing
again; `gen/pcb_lite.py labels` only redoes the silkscreen. The built boards are r2: changes to the board belong in
a new revision.

### What to watch when routing

- Freerouting does not connect ground pins to the ground plane and does not route wide tracks into fine-pitch
  parts. That is why `stitch` comes before routing, and wide nets must not end at such pins.
- Freerouting does not work the same way on every run. `gen/route.py` routes up to three more times if connections
  are left open, and saves after each pass. If a net stays open, its parts usually sit too far from a fine-pitch
  pin: move them closer in `placement()` in `gen/pcb_lite.py`.
- For the same reason no two runs give the same board. The file in the repository is the board that was built
  (r2); a fresh run from `place` gives a different routing and can leave a connection open, so check it with the
  DRC.
- A copper keep-out area in the board makes Freerouting hang while loading. Keep-out areas are therefore added
  only after routing.
- The interleaved data lines of the USB-C socket are laid by hand before routing (`usb_hand_tracks()` in
  `gen/pcb_lite.py`, with positions relative to the pads of the socket).

## Firmware and range program

```bash
pio run -d firmware/lite -e lite -t upload                 # build and upload over USB-C
python firmware/lite/tools/bt.py COM6 status selftest      # talk to the board (needs pyserial)
python firmware/lite/tools/bt.py COM6 -o schuss.csv arm:60 # arm, wait up to 60 s, save the recording
node stand/test/test_core.js                               # tests of the range program
```

`platformio.ini` pins the platform to `espressif32@8.0.0`, because the firmware fetches the data frames directly
at the SPI hardware and relies on the behaviour of this driver version.

The range program needs neither installation nor internet: `stand/starten.bat` opens it in Chrome or Edge.
Without a board you can look at it with "Try without a device". The interface language is switched with DE | EN
at the top right; on first start it is English unless the browser lists German among its languages.

## Limits

The conversion from strain to pressure (see "Waffe und Druckrechnung" in [stand/README.md](stand/README.md),
German) is not calibrated. It treats the barrel as a thick-walled tube and adds two corrections that are the
author's own estimates (axial load, share carried by the cartridge case). For the first range day the figures in
bar also rest on two values that were assumed, not measured: the inside diameter of the chamber from the cartridge
drawing and the usual gauge factor of the strain gauge. If either is off, all figures shift together.

After the range day the figures were checked against printed load data that state a pressure: for the measured
velocities, the line of those data sits on average 4 % above BullTrace's readings. Because a single powder can sit
beside that line, the check confirms the order of magnitude and no more: the true pressure may be up to a tenth
below the reading or up to a fifth above it. Details are in the
[article](https://bullistics.net/guides/articles/bulltrace-first-range-day-223-rem). The range program's hint text and
`stand/README.md` say the same.

The readings do not replace proof testing and are no reason to take a load beyond published load data.

## Safety

- Making and firing ammunition can cause serious injury, death and considerable damage to property.
- BullTrace is an uncalibrated, home-built device. Its readings are neither a safety clearance nor a load
  recommendation, and never the sole basis for a load.
- Use only published load data and stay within its limits.

There is no warranty for the device, the firmware or the programs, see [Licence](#licence).

## Bullistics

BullTrace came into being alongside [Bullistics](https://bullistics.net), software for load development and
interior ballistics for handloaders. The first range day with BullTrace is described in this article:
[First range day with BullTrace: 25 pressure traces from a .223 Rem.](https://bullistics.net/guides/articles/bulltrace-first-range-day-223-rem)
([Deutsch](https://bullistics.net/de/ratgeber/artikel/bulltrace-erster-messtag-223-rem)).

BullTrace runs without Bullistics. There is currently no integration for users of Bullistics.

## Licence

Copyright (c) 2026 chris (https://github.com/quatscher). The design, firmware and measuring program of BullTrace
are open: the software under the MIT License, the hardware (schematic, board, bill of materials) under
CERN-OHL-P v2.

- Firmware, range program and scripts (`firmware/`, `stand/`, `gen/`): MIT License, see [LICENSE](LICENSE).
- Schematic, board and bill of materials (`lite/`): CERN Open Hardware Licence Version 2 – Permissive
  (CERN-OHL-P v2), see [LICENSE-HARDWARE](LICENSE-HARDWARE). Without warranty, including any warranty of
  merchantability or fitness for a particular purpose.
- `stand/vendor/` contains third-party components under their own licences: Chart.js (MIT) and the typefaces
  Bricolage Grotesque, DM Sans and JetBrains Mono (OFL-1.1). The licence texts are included. The paper texture
  `paper-grain.svg` in the same folder is not a third-party component and is under the MIT License.
- Images in `docs/images/` are licensed CC BY 4.0, see [docs/images/LICENSE.md](docs/images/LICENSE.md).
- The names Bullistics and BullTrace and the associated marks are not covered by the licences. Bullistics is the
  subject of a pending trademark application.

Source of the hardware documentation (Source Location as defined in CERN-OHL-P): https://github.com/quatscher/bulltrace
