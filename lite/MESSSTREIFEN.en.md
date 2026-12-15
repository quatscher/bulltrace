**English** · [Deutsch](MESSSTREIFEN.md)

# Gluing on and connecting the strain gauges

For BullTrace Lite r2 and foil strain gauges with 350 Ω (for example BF350-3AA with enamelled wires soldered on).

This is a translation of [MESSSTREIFEN.md](MESSSTREIFEN.md). Like the original, the guide itself reflects the state
of 28 November 2026; the note on the state after the first range day is of 15 December 2026. Texts of the range
program and on the board are quoted in German, with a translation in brackets.

Where the information comes from: the pin assignment of the connectors is read from the board design
(`gen/design_lite.py`, board file). The gluing follows the usual procedure for foil strain gauges with
cyanoacrylate glue. The figures for the expected signal are my own estimates.

**State of 15 December 2026:** so far one gauge has been glued to a barrel and connected to channel 1 following this
guide; 25 shots of .223 Rem. were recorded with it on 4 December 2026. The bridge voltage (1.845 V) and the
baseline (−4.6 to −4.7 mV over the whole day) were as expected under "Checking". Two things did not match:

- Channel 1 showed about 12 µV of noise in the recordings, not the 3.4 µV given below. The cause is not known (see
  "Durchsicht durch einen Kollegen und Rauschen am ersten Messtag" in [README.md](README.md), German). So this
  setup did not keep the limit of 7 µV from the table under "If something is wrong"; the curves could be evaluated
  all the same.
- The peaks were 211 to 389 µV at the bridge; the estimate beforehand was 0.7 mV.

The calibration step has never been run with a gauge connected; what is said about it below is untried. The text of
the guide from here on is unchanged since 28 November 2026.

## Order of work

Do not go straight to the barrel. Each step checks something that would be tedious to find on the barrel:

1. Prepare the cable with its connector.
2. For practice, glue one gauge to a piece of flat steel or a steel ruler, connect it, check it, bend it.
3. Only then glue the gauge to the barrel.

## What you need

- strain gauges 350 Ω, plus two or three spares (one is easily lost while gluing)
- cyanoacrylate glue (superglue), thin and fresh (an old, opened bottle cures badly)
- abrasive paper, grit 320 to 400
- isopropanol or acetone, lint-free cloths or cotton buds
- clear adhesive tape (for picking up and aligning the gauge)
- a piece of Teflon film or baking paper for pressing down
- Kapton tape for insulating and covering
- cable: two cores and a shield, thin and flexible, about 1 m at most. A twisted pair from a network cable will
  also do for a start; if the cable has a foil or a braid, that is the shield.
- JST PH connector, 3-pin, 2.0 mm pitch
- soldering iron with a fine tip, solder, tweezers, magnifier
- multimeter
- micrometer for the outside diameter

## Connector and cable

The gauges go to **J3 (silkscreen "KANAL 1", channel 1)** and **J4 ("KANAL 2", channel 2)**. Looking at the board
from above, with the openings of the connectors facing you:

```
        KANAL 1
     ┌───────────┐
     │  1  2  3  │
     └───────────┘
        left → right
```

| Pin | Meaning | What goes there |
|---|---|---|
| 1 (left) | bridge excitation | one wire of the gauge |
| 2 (middle) | signal | the other wire of the gauge |
| 3 (right) | ground | the shield of the cable |

- The gauge has no polarity: it does not matter which of its two wires goes to 1 and which to 2.
- **The shield is connected at the board only** (pin 3). At the barrel it stays open and is insulated; it must
  not touch the barrel.
- Ready-crimped connector cables do not have uniform colours. What counts is the position in the connector, not
  the colour. Best plug it in and label the cores from left to right.
- Check with the multimeter (continuity tester, device switched off): pin 3 has continuity to the test point
  "GND", pin 1 to the test point "EXC1" (for channel 2: "EXC2").
- Swapping the three cores cannot destroy anything: the excitation runs through 200 Ω, the inputs are protected.
  The self-test shows the fault as "Eingang offen" (input open).

## Where the gauge goes

- **Over the chamber**, on the barrel itself, not on the receiver.
- **Orientation: across.** The gauge measures only in the direction of the fine lines of its grid. These lines
  must run around the barrel, that is, across the barrel axis: what is measured is how the barrel expands in
  circumference. On the BF350-3AA the grid runs along the long side of the foil, so the long side goes across the
  barrel; look with the magnifier before you glue.
- **Position along the barrel: level with the case body**, in front of the thick case head and behind the
  shoulder. There the case wall is thin and the pressure reaches the barrel. (This only describes where the gauge
  sits between breech and muzzle, not how it is turned.)

  ```
  breech                                                    muzzle
  ══════════════════════════════════════════════════════════════   barrel from the side
     │  case head  │        case body       │ shoulder │ bullet
                              ┃┃┃
                              ┃┃┃   gauge: grid lines at right angles to the barrel axis,
                              ┃┃┃   they run around the barrel
  ══════════════════════════════════════════════════════════════
  ```
- **Clear of anything that presses:** not under a mount, not where the stock touches. The cable must not get
  pinched between barrel and stock later either.
- **Measure and write down before gluing** (afterwards you can no longer get at it cleanly):
  - outside diameter of the barrel exactly at the gluing spot, with the micrometer
  - distance of the gluing spot from the bolt face
  - in addition, from the dimensions of the cartridge: inside diameter of the chamber at this spot and the wall
    thickness of the case there

  These four values belong in the weapon fields of the range program.

## Gluing

Unload the weapon, take the bolt out. The barrel should be at room temperature.

1. **Mark the spot.** Two guide lines with adhesive tape or pencil: the position along the barrel and the centre
   of the gauge.
2. **Abrade.** Matt an area of about 15 × 15 mm crosswise with grit 320 to 400. The glue holds best on bare steel.
   That leaves a visible spot in the bluing, which must be protected against rust afterwards. Whether
   cyanoacrylate holds over many shots on intact bluing that has only been degreased, I do not know; paint and
   coatings must come off in any case.
3. **Degrease.** Wipe with isopropanol or acetone, always in one direction, each time with a fresh part of the
   cloth, until the cloth stays clean. Do not touch the area after that.
4. **Pick up the gauge.** Hold the gauge with the tweezers at the edge of the foil, never at the grid. Lay it on a
   clean surface with the top side up (that is where the solder pads and wires are) and put a piece of clear
   adhesive tape over it so that the gauge sticks to it.
5. **Align.** Put the tape with the gauge on the barrel and align it: grid lines around the barrel, centre on the
   guide lines. The wires should point away to the side.
6. **Fold open.** Leave the tape stuck on one side and lift it from the other side far enough that the gauge is
   free and its gluing face points up.
7. **Apply glue.** A small drop on the spot on the barrel, no more. Too much glue gives a thick, soft layer, and
   the gauge then reads too little.
8. **Press down.** Fold the tape back in one movement so that the glue is pushed along ahead of the gauge. Put
   the Teflon film over it at once and press firmly with your thumb for at least a minute, without slipping.
9. **Pull off the tape.** After two to three minutes, pull it off flat and slowly, away from the gauge. If a
   corner of the gauge lifts while you do, the gauge is lost: scrape it off, abrade again, take a new gauge.
10. **Let it cure.** At least an hour before soldering, better overnight before the first shot.

## Connecting the cable at the barrel

1. **Base.** Stick a piece of Kapton tape on the barrel next to the gauge. The solder joints will lie on it later,
   so that no bare wire touches the barrel.
2. **Tin the enamelled wires.** The wires of the gauge are enamelled. Strip the enamel from the last 3 to 4 mm:
   with a drop of solder on a hot tip (about 380 to 400 °C) until the enamel floats off, or carefully with fine
   abrasive paper. Do not pull on the wire; the solder pads on the gauge tear off easily.
3. **Solder.** Tin the two cores of the cable and solder one wire of the gauge to each. Solder briefly and
   without lingering.
4. **Strain relief.** Fix the cable to the barrel with adhesive tape or a cable tie a few centimetres away from
   the gauge. The thin wires in between stay in a loose bow and carry no load. Otherwise the recoil tears off the
   solder pads.
5. **Shield.** Cut it short at the barrel and insulate it.
6. **Cover.** Cover gauge and solder joints with Kapton tape, against knocks, sweat and moisture.

## Checking

First with the multimeter, cable not yet plugged in:

| Measurement | Expected | If not |
|---|---|---|
| resistance between the two cores | 350 Ω, at most 1 to 2 Ω more | much more or infinite: solder joint or wire broken; clearly less: short circuit |
| resistance from each core to the bare barrel | no continuity (display "OL", over 20 MΩ) | a wire or a solder joint touches the barrel, or the glue does not insulate |

Then plug in and, in the range program under "Gerät prüfen und einstellen" (check and set up the device):

| Check | Expected |
|---|---|
| self-test, bridge voltage | about 1.85 V (without a gauge it is 2.24 V) |
| self-test, noise of the channel | about 3.4 µV at 31.25 kSPS; up to twice that counts as fine |
| self-test, baseline | within ±20000 µV. A few thousand µV are usual, because gauge and completion resistors are not exactly equal; the device subtracts the baseline. |
| calibration step | deviation below 1 % |

On the practice piece in addition: arm the device and bend the sheet or tap on it. A recording must come, with a
deflection upwards when the gauge is stretched. On the barrel this cannot be produced by hand; there, self-test and
calibration step are enough.

## If something is wrong

| Display | Likely cause |
|---|---|
| "Eingang offen, Messwert am Anschlag" (input open, reading at the limit), bridge voltage about 2.24 V | gauge not in the circuit: wrong pins, wire or solder joint broken, connector not fully plugged in |
| baseline far outside ±20000 µV | wrong gauge (120 Ω instead of 350 Ω), gauge overstretched or kinked while gluing, bad solder joint |
| noise clearly above 7 µV | shield not connected, loose contact, cable close to the laptop's power supply. Unplug the laptop from its power supply as a test. |
| calibration step deviates by more than 1 % | contact resistance in the connector or at a solder joint, gauge with a different resistance |
| baseline drifts slowly | glue not yet cured, barrel getting warm, moisture under the cover |
| continuity between a core and the barrel | solder joint or wire lies against the barrel: renew the Kapton tape underneath |

## At the range

- **Heat:** the gauge is specified for −30 to 80 °C, cyanoacrylate softens from about 80 °C. Let the barrel cool
  between shots; over the chamber the barrel warms up more slowly than further forward.
- **Baseline:** a warm barrel shifts the baseline. That is not critical, the device subtracts it anew before every
  shot.
- **Before the first shot:** self-test and calibration step, so that both are saved with the shot.
- **Trigger threshold:** the default of 100 µV fits. For orientation: for a barrel in .308 with 30 mm outside
  diameter at the chamber I expect roughly 500 to 600 µV at 3500 bar (my own estimate from the formulas in
  `stand/README.md`). On the first range day (.223 Rem., peaks of 211 to 389 µV) six electrical spikes and two
  cases of handling the rifle also triggered at 100 µV, and six shots went unrecorded because the device was no
  longer armed after that. So check before every shot that it is still armed. Firmware 2026-12-04 changes the
  trigger for this reason (see [README.md](README.md), German); it has not yet been tested on the device.
- **After the first shot:** if it says "Aufnahme sauber" (recording clean) and the curve looks like a pressure
  curve (steep rise, peak after a few tenths of a millisecond, slower fall), the gauge is seated. A deflection
  downwards or mere jitter points to a loosened bond or a loose wire.
- **Channel 2** (if used) is glued in the same way, likewise with the measuring direction around the barrel.
