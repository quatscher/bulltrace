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

## Ergebnis vom 11.11.2026 (Werte aus `gen/design.py`, Verstärkung 200)

`chain_ti.cir` – Sollverstärkung von der Signalquelle im Brückenzweig bis zum ADC-Eingang: 0,5 × 200,3 = 40,0 dB.

| Frequenz | Verstärkung | relativ |
|---|---|---|
| 1 kHz | 40,01 dB | 0,0 dB |
| 10 kHz | 39,96 dB | −0,1 dB |
| 20 kHz | 39,66 dB | −0,4 dB |
| 25 kHz | 38,80 dB | −1,2 dB |
| 30 kHz | 36,49 dB | −3,5 dB |
| 40 kHz | 28,49 dB | −11,5 dB |
| 50 kHz | 20,50 dB | −19,5 dB |
| 100 kHz | −6,74 dB | −46,8 dB |

- Ruhepegel am ADC-Eingang: 2,050 V (Soll 2,048 V)
- Sprung von 3 mV im Brückenzweig: Endwert +0,3005 V, Überschwingen 5,4 %

`overdrive_check.cir` – 300 mV im Brückenzweig, der INA849 läuft in die Begrenzung (+11,85 V):

- Filterausgang und ADC-Knoten maximal 4,96 V. Der ADC-Eingang ist nicht modelliert; seine Schutzdiode gegen REF
  (4,096 V) und die Schottky-Diode D9 übernehmen dann höchstens (4,96 V − 4,396 V) / 68 Ω = 8,3 mA (Grenzwert 10 mA).
- Am Eingang der ersten Filterstufe stehen 5,67 V; über R60 + R61 fließen dabei 0,9 mA in die Eingangsschutzdiode des OPA2192.
- Rund 0,15 ms nach Ende der Übersteuerung ist der Ausgang wieder auf dem Ruhepegel.
- Negative Übersteuerung (Lauf vom 11.11. mit Verstärkung 100): Filterausgang minimal 0,02 V, also nie negativ.

Nicht simuliert: Rauschen (Rauschanalyse braucht den Arbeitspunkt), Einschwingen des ADC-Abtastkondensators,
Stabilität der Puffer an der Kabelkapazität, die Schutzdioden D5/D6/D8/D9, Einschaltreihenfolge der Versorgungen.
