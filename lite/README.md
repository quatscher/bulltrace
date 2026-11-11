# BullTrace Lite – vereinfachte Testplatine

Zweck: mit möglichst wenig Elektronik echte Druckkurven am Lauf aufnehmen (Patronenlager und Mündung gleichzeitig)
und dabei klären, ob dieser einfache Aufbau für den Abgleich mit der Ballistik-Simulation genügt.
Stand 11.11.2026: Schaltplan geprüft (ERC 0/0), Platine erster Wurf. **Noch nichts gebaut, keine Firmware.**

Quelle der Wahrheit: `gen/design_lite.py`, `gen/design_lite_adc.py`. Erzeugen und prüfen:

```bash
python gen/build_lite.py                      # Schaltplan nach lite/, Prüfungen, PDF nach build/lite/
KP="/c/Program Files/KiCad/10.0/bin/python.exe"
"$KP" gen/pcb_lite.py place && "$KP" gen/pcb_lite.py stitch && "$KP" gen/pcb_lite.py route 30
"$KP" gen/pcb_lite.py clean && "$KP" gen/pcb_lite.py finish
```

## Aufbau

| Block | Bauteil | Bemerkung |
|---|---|---|
| Wandler | ADS131M04 (TSSOP-20) | 4 Kanäle gleichzeitig, 24 Bit, eingebauter Verstärker; LCSC C2862562 |
| Rechner | ESP32-S3-WROOM-1-N16R8 | USB-C direkt am Modul (Programmieren, Daten), Funk; LCSC C2913202 |
| Versorgung | TP4056, ME6211C33 (3,3 V), LP5907-3.0 (3,0 V rauscharm) | LiPo mit eigener Schutzschaltung, Schiebeschalter, Verpolschutz |
| Kanal 1 / 2 | je eine Viertelbrücke 350 Ω | am Lauf nur der Streifen (zwei Drähte + Schirm), Stecker J3 / J4 |
| Kalibrierung | 100 kΩ per Transistor zuschaltbar | definierter Sprung von 0,087 % der Brückenspannung (≈ 1740 µε bei k = 2) |

## Zahlen aus dem Datenblatt des ADS131M04 (TI SBAS890D)

| | 31,25 kSPS (OSR 128) | 62,5 kSPS (OSR 64) |
|---|---|---|
| Bandbreite (−3 dB, sinc3, berechnet) | 8,2 kHz | 16,4 kHz |
| Einschwingzeit nach einem Sprung (berechnet) | 96 µs | 48 µs |
| Rauschen bei Verstärkung 32 | 3,4 µV | 5,6 µV |

- Takt 8,000 MHz vom ESP32 (statt nominell 8,192 MHz), daher 31,25 / 62,5 kSPS.
- Der Eingang verträgt bei Verstärkung ≥ 8 höchstens AVDD − 1,8 V = 1,2 V. Deshalb bekommt jede Brücke über 200 Ω
  nur etwa 1,9 V; ihre Mittenspannung liegt bei 0,95 V.
- Erwartetes Signal einer Gewehrpatrone (≈ 740 µε): 0,7 mV → Signal-Rausch-Abstand etwa 200:1 bei 31 kSPS,
  etwa 125:1 bei 62 kSPS. Das ist rund zehnmal schlechter als beim großen Entwurf, für einen ersten Abgleich aber brauchbar.
- Der Wandler hat nur eine interne Referenz. Kanäle 2 und 3 messen deshalb die beiden Brückenspannungen mit;
  die Firmware teilt Signal durch Speisung.
- Das Datenblatt widerspricht sich bei 64 kSPS (eine Tabelle nennt 32 kSPS als Maximum). Am Aufbau prüfen.

## Was die Firmware können muss (noch nicht geschrieben)

1. Takt 8 MHz erzeugen, Wandler einstellen (Kanal 0/1 Verstärkung 32, Kanal 2/3 Verstärkung 1).
2. Jede Abtastung abholen: der Wandler puffert nur zwei Werte, also alle 32 µs bzw. 16 µs. Ringpuffer im Speicher.
3. Auslösen, wenn Kanal 0 über eine Schwelle steigt; Vorlauf und Nachlauf speichern; Ruhepegel abziehen.
4. Funk während der Aufnahme aus.
5. Kalibriersprung und Selbsttest (Rauschen, Brückenabgleich, Brückenspannung, Akkuspannung) per Befehl.
6. Rohdaten als Datei über USB ausgeben (Zeit, Kanal 0–3, Akku), später über Funk.

## Offene Punkte und Risiken

- Zeitauflösung: schnelle Anteile über etwa 8–16 kHz sieht dieses Gerät nicht. Liegt die gemessene Anstiegszeit
  nahe an der Einschwingzeit des Wandlers, war das Signal schneller als das Gerät.
- Ob der ESP32 den Takt sauber genug liefert und 31–62 kHz Abholrate zuverlässig schafft, ist nicht belegt.
- Funk und USB sitzen wenige Zentimeter neben Mikrovolt-Signalen.
- LP5907 und ME6211: Pinbelegung aus der KiCad-Bibliothek, nicht am Datenblatt gegengeprüft. Vor dem Bestellen prüfen.
- Bestellnummern bis auf Wandler, ESP32, ME6211, LP5907, TP4056 offen.
- Keine unabhängige Gegenprüfung wie beim großen Entwurf.
