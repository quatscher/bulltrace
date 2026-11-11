# Simulation der Analogkette

Simulator: ngspice 46, als `ngspice.dll` in KiCad 10 enthalten (keine Installation nötig).

```bash
"/c/Program Files/KiCad/10.0/bin/python.exe" sim/ngspice_run.py sim/chain_ideal.cir   # idealisierte Verstärker
"/c/Program Files/KiCad/10.0/bin/python.exe" sim/ngspice_run.py sim/chain_ti.cir      # Hersteller-Modelle von TI
```

## Hersteller-Modelle (nicht im Repository)

`sim/models/` ist von Git ausgenommen, die Modelle gehören TI. Zum Nachstellen herunterladen und nach `sim/models/` entpacken:

| Datei | Quelle |
|---|---|
| `INA849.LIB` | https://www.ti.com/lit/zip/sbombj7 (INA849 PSpice Model Rev. A) |
| `OPAx192.LIB` | https://www.ti.com/lit/zip/sbom862 (OPAx192 PSpice Model Rev. F) |

In `OPAx192.LIB` sind für ngspice zwei Anpassungen nötig (reine Schreibweise, keine Wertänderung):
die Schaltermodelle `_S1`/`_S2` umbenennen in `SWBLK1`/`SWBLK2` und ihre Parameter in Klammern setzen:
`.MODEL SWBLK1 VSWITCH(ROFF=1E9 RON=10M VOFF=0.0 VON=10M)`.

Der Gleichstrom-Arbeitspunkt (`op`, `ac`, `noise`) konvergiert mit diesen Modellen unter ngspice nicht.
`chain_ti.cir` rechnet deshalb alles im Zeitbereich (Sinus je Frequenz, Sprung, Übersteuerung).

## Ergebnis vom 11.11.2026 (`chain_ti.cir`, Werte aus `gen/design.py`)

Sollverstärkung von der Signalquelle im Brückenzweig bis zum ADC-Eingang: 0,5 × 100,3 = 34,0 dB.

| Frequenz | Verstärkung | relativ |
|---|---|---|
| 1 kHz | 34,01 dB | 0,0 dB |
| 10 kHz | 33,95 dB | −0,1 dB |
| 20 kHz | 33,65 dB | −0,4 dB |
| 25 kHz | 32,79 dB | −1,2 dB |
| 30 kHz | 30,48 dB | −3,5 dB |
| 40 kHz | 22,48 dB | −11,5 dB |
| 50 kHz | 14,49 dB | −19,5 dB |
| 100 kHz | −12,75 dB | −46,8 dB |

- Ruhepegel am ADC-Eingang: 2,049 V (Soll 2,048 V)
- Sprung von 3 mV im Brückenzweig: Endwert +0,1505 V, Überschwingen 5,4 %
- Übersteuerung positiv (INA849 bei +11,87 V): Filterausgang und ADC-Knoten maximal 4,96 V.
  Der ADC-Eingang ist nicht modelliert; seine Schutzdiode gegen REF (4,096 V) übernimmt dann
  höchstens (4,96 V − 4,396 V) / 68 Ω = 8,3 mA und bleibt unter dem Grenzwert von 10 mA.
- Übersteuerung negativ (INA849 bei −11,90 V): Filterausgang minimal 0,02 V, also nie negativ.

Nicht simuliert: Rauschen (Rauschanalyse braucht den Arbeitspunkt), Einschwingen des ADC-Abtastkondensators,
Stabilität der Puffer an der Kabelkapazität.
