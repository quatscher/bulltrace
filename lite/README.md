# BullTrace Lite – vereinfachte Testplatine

Zweck: mit möglichst wenig Elektronik echte Druckkurven am Lauf aufnehmen (Patronenlager und Mündung gleichzeitig)
und dabei klären, ob dieser einfache Aufbau für den Abgleich mit der Ballistik-Simulation genügt.
Stand 12.11.2026: Schaltplan und Platine geprüft (ERC 0/0, DRC ohne Befund), unabhängig gegengeprüft, Firmware übersetzt,
Bestellunterlagen fertig (siehe `BESTELLUNG.md`). **Noch nichts bestellt, gebaut oder gemessen.**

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
| Kanal 1 / 2 | je eine Viertelbrücke, Streifen 350 Ω | am Lauf nur der Streifen (zwei Drähte + Schirm), Stecker J3 / J4; Ergänzung auf der Platine 348 Ω |
| Kalibrierung | 100 kΩ per Transistor zuschaltbar | definierter Sprung von 0,087 % der Brückenspannung (≈ 1737 µε bei k = 2) |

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

## Was die Firmware können muss (umgesetzt in `firmware/lite/`, auf Hardware noch nicht gelaufen)

1. Takt 8 MHz erzeugen, Wandler einstellen (Kanal 0/1 Verstärkung 32, Kanal 2/3 Verstärkung 1).
2. Jede Abtastung abholen: der Wandler puffert nur zwei Werte, also alle 32 µs bzw. 16 µs. Ringpuffer im Speicher.
3. Auslösen, wenn Kanal 0 über eine Schwelle steigt; Vorlauf und Nachlauf speichern; Ruhepegel abziehen.
4. Funk während der Aufnahme aus.
5. Kalibriersprung und Selbsttest (Rauschen, Brückenabgleich, Brückenspannung, Akkuspannung) per Befehl.
6. Rohdaten als Datei über USB ausgeben (Zeit, Kanal 0–3, Akku), später über Funk.

## Unabhängige Gegenprüfung (11.11.2026)

Gegen die Datenblätter geprüft: keine Pinout-, Footprint- oder Verdrahtungsfehler; alle verwendeten ESP32-Pins sind frei
von Boot-Funktionen. Eingearbeitet:

- Der Schiebeschalter (nur 50 mA belastbar) liegt nicht mehr im Strompfad, sondern schaltet die Freigabe der Regler.
- Die Leitung vom Stecker zum Wandler ist geteilt (110 Ω, Klemmdiode, 110 Ω).
- Der Analogregler wird vom ESP32 geschaltet (ANA_EN, IO16); definierte Pegel an Takt und SPI während des Resets.
- Firmware korrigiert die Belastung des Brückenspannungs-Teilers durch den Wandlereingang (0,22 %).

Nachgerechnete Arbeitspunkte (mit 348 Ω Ergänzung, Stand 12.11.2026): Brücke 1,85 V, Mittenspannung 0,92 V (Grenze des
Wandlers 1,2 V); Streifen abgezogen: 1,12 V, weiterhin zulässig. Fester Versatz −2,7 mV (348 Ω gegen 350 Ω).
Kalibriersprung −1,604 mV ≙ 1737 µε. Signal bei 740 µε: 0,683 mV → 201:1 bei 31 kSPS, 122:1 bei 62 kSPS.

## Prüfung von Layout und Fertigungsdaten (12.11.2026)

Zwei unabhängige Prüfungen vor der Bestellung. Eingearbeitet:

- USB-Buchse bündig an die Platinenkante (saß 0,75 mm dahinter, der Stecker wäre nicht sicher eingerastet).
- Stützkondensatoren direkt an die Pins von Wandler, ESP32 und Reglern (vorher bis 22 mm entfernt, jetzt 2–5 mm ohne Lagenwechsel).
- Taktwiderstand an den ESP32, Differenzkondensatoren und Spannungsteiler an die Wandlereingänge.
- Messpunkte neben ihr Netz (vorher bis 70 mm lange Stichleitungen, eine davon dicht an den Streifensteckern).
- Beschriftung: Akkupolung, Kanäle, Taster, Schalter, Messpunkte.
- Bestückungsdatei: Drehwinkel von U1, U3, U4, U5 und J2 korrigiert, Mittelpunkte von U5, J1 und SW1 korrigiert
  (aus den EasyEDA-Footprints der bestellten Bauteile abgeleitet).

Geprüft und in Ordnung: durchgehende Massefläche, Abstand der Messsignale zu Takt, SPI und USB, kupferfreier
Antennenbereich, Lötflächen gegen die bestellten Bauteile, Gerber- und Bohrdaten, Stückliste gegen Bestückungsdatei.
Nicht geändert: Der Schiebeschalter sitzt 2,65 mm hinter der Unterkante (für ein Gehäuse später nach außen setzen);
USB D+/D− sind kein enges Leitungspaar (für USB Full Speed ausreichend).

## Bedienhinweise, die sich aus der Schaltung ergeben

- **Akku ist Pflicht.** Ohne Akku läuft das Gerät am USB nicht stabil (der Lader schaltet bei kleiner Last ab).
- **Zum Programmieren einschalten**, zum Laden ausschalten (sonst beendet der Lader die Ladung nicht).
- **Nie USB anstecken, wenn der Akku verpolt angeschlossen ist** – der Verpolschutz wirkt dann nicht vollständig.
  Polung des Akkusteckers vor dem ersten Anschließen gegen die Platine prüfen (JST-PH-Akkus sind nicht einheitlich belegt).
- Unter etwa 3,6 V Akkuspannung reicht der 3,3-V-Regler für Funk-Sendespitzen nicht mehr.

## Offene Punkte und Risiken

- Firmware `firmware/lite/` übersetzt, ist aber auf Hardware noch nicht gelaufen.
- Kein Überspannungsschutz für Entladungen direkt am Streifenstecker außer den Klemmdioden.
- Die 10-µF-Kondensatoren an den Brückenspeisungen können bei Erschütterung mikrofonisch wirken.

- Zeitauflösung: schnelle Anteile über etwa 8–16 kHz sieht dieses Gerät nicht. Liegt die gemessene Anstiegszeit
  nahe an der Einschwingzeit des Wandlers, war das Signal schneller als das Gerät.
- Ob der ESP32 den Takt sauber genug liefert und 31–62 kHz Abholrate zuverlässig schafft, ist nicht belegt.
- Funk und USB sitzen wenige Zentimeter neben Mikrovolt-Signalen.
- Drehwinkel und Mittelpunkte in der Bestückungsdatei sind aus Bauteildaten abgeleitet, nicht am Aufbau bestätigt;
  in der Vorschau von JLCPCB prüfen (siehe `BESTELLUNG.md`).
