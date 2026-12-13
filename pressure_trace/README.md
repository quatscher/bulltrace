# BullTrace – der große Entwurf

Präzise Messkette für den Druckverlauf im Lauf: Viertelbrücke mit einem Messstreifen (350 Ω) am Lauf,
Instrumentenverstärker, Filter, Wandler mit 16 Bit, Teensy 4.1 als Rechner und ESP32-S3 für den Funk.

**Stand: Schaltplan und Platine sind fertig, gebaut und gemessen ist nichts, eine Firmware gibt es nicht.**
Gebaut und in Betrieb ist die vereinfachte Testplatine in [`lite/`](../lite/README.md).

Die Dateien in diesem Ordner sind erzeugt. Quelle ist `gen/design.py`; wie daraus Schaltplan und Platine
entstehen, steht in der [README im Wurzelordner](../README.md).

## Blätter des Schaltplans

```
pressure_trace.kicad_sch  (oberstes Blatt, nur Blattsymbole; alle Netze zwischen den Blättern sind globale Label)
├── 01_power_supply   USB-C → TP4056 → LiPo → TPS61088 (5 V) → AMS1117 (3,3 V), TPS65131 (±15 V)
│                     → LT3045/LT3094 (±12 V), REF5040, LP2985 (+5V_A, +3V3_A), Puffer OPA2192
├── 02_dms_input      Brückenergänzung auf der Platine (ein Streifen am Lauf), RC-Filter, Klemmdioden BAV199, 1-Wire
├── 03_amplifier      INA849 (G = 200, REF auf gepufferten 2,048 V)
├── 04_filter         Sallen-Key 4. Ordnung, Butterworth 30 kHz (OPA2192 an +5V_A)
├── 05_adc            ADS8866 (AVDD 3,3 V, DVDD 3,3 V, REF 4,096 V, 3-Draht-Betrieb)
├── 06_teensy         Teensy 4.1 (gesteckt)
├── 07_esp32          ESP32-S3-WROOM-1U mit Programmierstecker
└── 08_connectors     Sensorstecker 8-polig, Sternpunkt, LEDs, Taster, Testpunkte
```

## Versorgungsnetze

| Netz | Spannung | Quelle |
|---|---|---|
| `+VBUS` / `CHG_VCC` | 5 V | USB-C |
| `+VBAT` | 3,3–4,2 V | LiPo (hinter dem Verpolschutz-FET) |
| `+VSYS` | = VBAT | hinter dem externen Schalter (J5) |
| `+5V_DIG` | 5 V | Aufwärtswandler TPS61088 |
| `+3V3` | 3,3 V | AMS1117-3.3 (ESP32, DVDD des Wandlers, Pull-ups). Der 3V3-Pin des Teensy ist nicht angeschlossen |
| `+12V_RAW` / `-12V_RAW` | ≈ ±14 V | TPS65131 (Aufwärtswandler und Inverter mit Spulen, keine Ladungspumpe; Grenze des Bausteins ±15 V) |
| `+12V_CLEAN` / `-12V_CLEAN` | ±12 V | LT3045 / LT3094 |
| `+4V096_REF` | 4,096 V | REF5040 |
| `+5V_BRIDGE` | 4,096 V | OPA2192 als Puffer der Referenz (der Netzname ist älter als die Schaltung) |
| `INA_REF` | 2,048 V | OPA2192 als Puffer eines Teilers 10k/10k |
| `+5V_A` | 5 V | LP2985-5.0 aus `+12V_CLEAN` (Filter und Treiber des Wandlers) |
| `+3V3_A` | 3,3 V | LP2985-3.3 aus `+5V_A` (AVDD des ADS8866, höchstens 4 V zulässig) |
| `AGND` / `DGND` | 0 V | nur über die Netzbrücken NT1/NT2 am Sternpunkt `GND_STAR` verbunden |

## Worauf der Entwurf achtet

**Analoge Genauigkeit**

- Brückenwiderstände 0,05 %, 5 ppm/K
- Verstärkungswiderstand des INA849 0,05 %, 10 ppm/K; Leiterbahn kürzer als 5 mm, geringe und symmetrische
  Streukapazität
- Filterwiderstände 1 %, 25 ppm/K; alle Kondensatoren im Signalweg C0G, näher als 5 mm am Verstärker
- ADS8866: 10 µF unmittelbar an REF, je 1 µF an AVDD und DVDD ohne Durchkontaktierung. Der Eingang darf
  REF + 0,3 V nie mit mehr als 10 mA überschreiten; das stellen die 5-V-Versorgung des Verstärkers und 68 Ω sicher.

**Masse**

- LT3045/LT3094 und alle analogen Bausteine an AGND; Schaltregler, Teensy, ESP32 und Lader an DGND
- Sternpunkt (NT1/NT2) am Wandler

**Layout**

- Die Lötfläche unter dem LT3094 ist dessen negativer Eingang, nicht Masse.
- Die Fahne des AMS1117 ist VOUT, nicht Masse.
- TPS61088 und TPS65131: Spulen, Dioden, Ein- und Ausgangskondensatoren so nah wie möglich am Baustein,
  durchgehende Masse darunter.
- `±12V_CLEAN` kommt erst, nachdem der TPS65131 angelaufen ist.

## Prüfungen und offene Punkte

Eine unabhängige Prüfung gegen die Datenblätter (11.11.2026) fand keine Fehler bei Pinbelegung, Footprints oder
Polung. Ihre Befunde sind eingearbeitet: Klemmdiode D8 zwischen den Eingängen, Schottky-Diode D9 am Wandler,
470 Ω in den SPI-Leitungen, 1 Ω am Ausgang der Referenz, Rohspannungen ±14 V, Messung der Akkuspannung an Pin 14
des Teensy. Die Simulation der Analogkette mit den Modellen von TI steht in [`sim/README.md`](../sim/README.md).

Offen:

- Der OPA2192 (U9) arbeitet an 5 V im Übergangsbereich seiner Eingangsstufe; der OPA2320 passt auf denselben Platz.
- Es gibt keine Firmware.
- Die Bestellnummern (LCSC) sind unvollständig.
- Nichts ist gebaut oder gemessen.

Gefertigt werden soll bei JLCPCB: 4 Lagen, 1,6 mm FR4, SMD-Bestückung dort; Teensy 4.1, Stecker und Antenne von Hand.
