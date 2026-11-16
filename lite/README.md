# BullTrace Lite – vereinfachte Testplatine

Zweck: mit möglichst wenig Elektronik echte Druckkurven am Lauf aufnehmen (Patronenlager und Mündung gleichzeitig)
und dabei klären, ob dieser einfache Aufbau für den Abgleich mit der Ballistik-Simulation genügt.
Stand 15.11.2026 (Platine r2): zusätzlich ein Versuchseingang für eine Piezofolie. Schaltplan und Platine geprüft
(ERC 0/0, DRC ohne Befund), unabhängig gegengeprüft, Firmware übersetzt, Bestellunterlagen fertig (siehe `BESTELLUNG.md`).
**Noch nichts bestellt, gebaut oder gemessen.**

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
| Piezofolie | Ladungsverstärker TLV9061, 100 nF | Versuchseingang J5 für eine PVDF-Folie, misst gleichzeitig mit den Streifen; siehe unten |

## Zahlen aus dem Datenblatt des ADS131M04 (TI SBAS890D)

| | 31,25 kSPS (OSR 128) | 62,5 kSPS (OSR 64) |
|---|---|---|
| Bandbreite (−3 dB, sinc3, berechnet) | 8,2 kHz | 16,4 kHz |
| Einschwingzeit nach einem Sprung (berechnet) | 96 µs | 48 µs |
| Rauschen bei Verstärkung 32 | 3,4 µV | 5,6 µV |

- Takt 8,000 MHz vom ESP32 (statt nominell 8,192 MHz), daher 31,25 / 62,5 kSPS.
- Der Eingang verträgt bei Verstärkung ≥ 8 höchstens AVDD − 1,8 V = 1,2 V. Deshalb bekommt jede Brücke über 200 Ω
  nur etwa 1,85 V; ihre Mittenspannung liegt bei 0,92 V.
- Erwartetes Signal einer Gewehrpatrone (≈ 740 µε): 0,7 mV → Signal-Rausch-Abstand etwa 200:1 bei 31 kSPS,
  etwa 125:1 bei 62 kSPS. Das ist rund zehnmal schlechter als beim großen Entwurf, für einen ersten Abgleich aber brauchbar.
- Der Wandler hat nur eine interne Referenz. Kanal 2 misst deshalb die Brückenspannung 1 mit; die Firmware teilt
  Signal durch Speisung. Die Brückenspannung 2 wird seit r2 nicht mehr gemessen (Kanal 3 gehört der Piezofolie);
  die Firmware rechnet für Kanal 2 mit der Brückenspannung 1. Damit beide gleich sind, trägt die Speisung 2 dieselbe
  Last wie der Messteiler an Speisung 1 (R38/R39, 4 kΩ; ohne sie wäre sie 3,2 % höher). Restfehler durch Toleranzen
  der Widerstände und des Streifens: etwa 0,2 %; er zeigt sich im Kalibriersprung von Kanal 2.
- Das Datenblatt widerspricht sich bei 64 kSPS (eine Tabelle nennt 32 kSPS als Maximum). Am Aufbau prüfen.

## Was die Firmware können muss (umgesetzt in `firmware/lite/`, auf Hardware noch nicht gelaufen)

1. Takt 8 MHz erzeugen, Wandler einstellen (Kanal 0/1 Verstärkung 32, Kanal 2 Verstärkung 1, Kanal 3 einstellbar).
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

## Versuchseingang für eine Piezofolie (r2, 15.11.2026)

Zweck: eine PVDF-Folie (z. B. TE DT1-028K, etwa 1,4 nF) neben dem Messstreifen auf denselben Lauf setzen und beim
selben Schuss mitmessen. Der Messstreifen liefert den Maßstab, die Folie voraussichtlich die rauschärmere Kurve.
Ob die Folie am Lauf reproduzierbar misst, ist nicht belegt; dazu gibt es keine veröffentlichte Vergleichsmessung.

- Stecker J5 („PIEZO"): 1 = Signal (innere Elektrode), 2 = frei, 3 = Masse (äußere Elektrode und Schirm). Keine Speisung.
  Pin 2 ist frei, damit ein versehentlich gesteckter zweipoliger Akkustecker nie einen Stromkreis schließt.
- Ladungsverstärker U7 (TLV9061) mit C80 = 100 nF (C0G): Ausgang = 0,94 V − Ladung / 100 nF, also 10 mV je nC.
  R81 = 10 MΩ entlädt C80 mit 1 s Zeitkonstante; über ein Ereignis von 2 ms fällt das Signal um 0,2 % ab.
- Erwartete Ladung (Überschlag aus d31 = 23 pC/N, Folie 12 × 30 mm, 740 µε): 10–20 nC, also 0,1–0,2 V.
  Der Wandler misst bei Verstärkung 1 von −0,94 V bis +1,2 V mit 21 µV Rauschen (31 kSPS, Datenblatt Tabelle 7-1;
  bei 62 kSPS 75 µV) → etwa 5000:1.
  Ist das Signal kleiner, die Verstärkung des Kanals erhöhen (Befehl `pzgain`); ist es größer als 1 V, C80 vergrößern.
- Die Referenz von 0,94 V (R82 = 22 kΩ, R83 = 10 kΩ) liegt bei jeder Verstärkung im zulässigen Eingangsbereich des
  Wandlers, auch bei Verstärkung 8 mit ungünstigen Toleranzen (0,94 V + 0,15 V = 1,09 V gegen 1,14 V).
- Schutz wie an den Streifeneingängen: 1 kΩ (R85), Klemmdiode BAV199 (D7), 1 kΩ (R80). 4,2 V am Signalpin ergeben etwa 4 mA.
- Nach dem Einschalten oder Anstecken der Folie etwa 5 s warten: die Folie lädt sich auf 0,94 V, das ergibt einen
  Sprung von rund 15 mV, der mit 1 s abklingt.
- Genauigkeit des Ladungsmaßstabs: C80 hat 5 % Toleranz.
- Ruhepegel: Leckstrom der Klemmdiode (höchstens 5 nA) und ein feuchtes oder verschmutztes Kabel verschieben den
  Ausgang über die 10 MΩ (5 nA ≙ 50 mV). Bei Verstärkung 1 unkritisch, bei hoher Verstärkung `piezo ruhe_mV` im
  Selbsttest ansehen.
- Das Kabel zur Folie festlegen: bewegte Kabel erzeugen an einem Ladungseingang Störsignale.
- Messpunkt TP7 („PZ"): Ausgang des Verstärkers hinter 330 Ω, für das Oszilloskop.
- Die Folie verträgt laut Händlerangabe höchstens 60 °C: nicht an einen heißgeschossenen Lauf.
- Umrechnung in Dehnung oder Druck: nur über den Vergleich mit dem Messstreifen am selben Lauf.

### Unabhängige Prüfung des Piezo-Eingangs (15.11.2026)

Geprüft und in Ordnung: Pinbelegung von U7, J5, D7 gegen Datenblatt und Platine, Arbeitspunkt, Stabilität,
Eingangsbereiche, Registerwerte der Firmware, Leitungslängen (Summenknoten 8 mm, ohne Lagenwechsel), Stückliste und
Bestückungsdaten. Die Leitungsführung der Messstreifen-Kanäle und die Stützkondensatoren sind gegenüber r1 nicht
schlechter geworden. Eingearbeitet:

- Die Klemmdiode saß ohne Vorwiderstand am Stecker; ein falsch gesteckter Akku hätte sie zerstören können → R85 ergänzt, Pin 2 frei.
- Ohne den Messteiler wäre die Speisung von Brücke 2 um 3,2 % höher gewesen als die gemessene Speisung 1 → Ersatzlast R38/R39.
- Die Firmware merkt sich Verstärkung und Abtastrate zum Zeitpunkt der Aufnahme und rechnet je Abtastung ohne
  Gleitkomma-Divisionen. Der Zeittest (`zeittest`) sollte mit dieser Fassung wiederholt werden, sobald ein Entwicklungsboard da ist.

## Zweite Gesamtprüfung (15.11.2026)

Drei unabhängige Prüfungen über die ganze Platine: Schaltung gegen die Datenblätter, Layout mit Fertigungsdaten,
Firmware. Kein Fehler an Pinbelegungen, Lötflächen, Arbeitspunkten, Bestückungsdaten oder Gerber-Dateien; die
Drehwinkel aller 103 Bauteile wurden unabhängig neu hergeleitet und stimmen. Die nachträglichen Änderungen von r2
(R85, freier Pin 2 an J5, Ersatzlast R38/R39) sind bestätigt.

Eingearbeitet an der Platine (nur Bauteilwerte und Beschriftung, Leitungsführung unverändert):

- R82 22 kΩ statt 20 kΩ: Referenz des Piezo-Eingangs 0,94 V, damit Verstärkung 8 sicher im Eingangsbereich liegt.
- R13 100 Ω statt 330 Ω: die grüne LED (Flussspannung bis 3,1 V) wäre an 3,3 V kaum sichtbar gewesen.
- Beschriftung „PZ" neben statt über den Messpunkt (lag auf einer Lötfläche).

Eingearbeitet in der Firmware:

- Der eigene Code wurde ohne Optimierung übersetzt und rechnete je Abtastung mehrfach in Gleitkomma; 62,5 kSPS
  wären damit sehr wahrscheinlich nicht zu halten gewesen, und die Überlastung wäre in den Daten nicht aufgefallen.
  Jetzt `-O2`, je Abtastung nur noch Ganzzahlrechnung.
- Takt des Wandlers: Die Voreinstellung des Arduino-Kerns (40-MHz-Quarz als Quelle) hätte 50/75 ns ergeben, genau
  die Grenze des Datenblatts (mind. 49 ns, 40–60 %). Jetzt 80 MHz als Quelle, 62,5/62,5 ns. Beim ersten
  Einschalten mit dem Oszilloskop ansehen.
- Jeder Rahmen wird geprüft (Prüfsumme, Statuswort), Register werden zurückgelesen. Ein Neustart des Wandlers
  (er fiele auf Verstärkung 1 zurück) wird erkannt.
- Jede Aufnahme trägt ihre Güte im Kopf: `rate_ist`, `verloren`, `late`, `rahmenfehler`. Ist etwas davon nicht in
  Ordnung, steht eine Warnzeile in der Ausgabe. Dateikennung jetzt `bulltrace_lite v2`.
- Befehle werden streng geprüft (`thr 0` oder ein Tippfehler lösten vorher bei jedem Rauschen aus); `rate`, `cal`,
  `pzgain` und `dump` sind gesperrt, solange das Gerät scharf ist; neuer Befehl `disarm`.
- Nach jedem Umschalten lässt die Firmware den Wandler einschwingen und setzt den Ruhepegel neu.

Bewusst nicht geändert:

- Antenne: Das Funkmodul sitzt mittig am rechten Rand, die Antenne liegt über Platinenmaterial (ohne Kupfer) statt
  überzustehen. Espressif empfiehlt eine Ecke mit überstehender Antenne. Folge wäre geringere Reichweite; die
  Firmware nutzt den Funk nicht. Für eine spätere Fassung mit Funk: Modul in die Ecke, Rand kürzen.
- Befestigungsloch H3 (unten, zwischen J4 und J5): Zwei Leiterbahnen (+3V0_A, PZ_OUT) laufen 3,0 und 3,5 mm neben
  der Lochmitte unter dem Lötstopplack. Dort oben nur eine Kunststoffschraube oder Kunststoffscheibe verwenden.
- Bezeichner im Bestückungsdruck sind 0,8 mm hoch und können blass ausfallen; die Funktionsbeschriftungen sind größer.
- Der Brückenspannungs-Messwert hat etwa 0,1 % zusätzliche Unsicherheit durch den Eingangsstrom des Wandlers
  (0,6 µA typ.). Abweichungen des Kalibriersprungs unter 0,5 % sind deshalb unauffällig.
- Vorzeichen: Der Streifen ist der obere Brückenzweig. Druck (Dehnung) ergibt eine **negative** Spannung, wie der
  Kalibriersprung. Für den Vergleich mit der Simulation das Vorzeichen umkehren.
- t = 0 in der Aufnahme ist die dritte Abtastung in Folge über der Schwelle, nicht der erste Anstieg.

Die Korrekturen aus dieser Prüfung sind übersetzt und mit ERC/DRC geprüft, aber nicht noch einmal unabhängig gegengelesen.

## Erster Funktionstest am Luftgewehr (Überschlag, nicht gemessen)

Ein Luftgewehr eignet sich, um Kleben, Verkabelung, Auslösung und Datenausgabe zu üben, nicht für eine
Druckmessung: Bei etwa 100 bar sind rund 10 µε und etwa 9 µV an der Brücke zu erwarten, das Rauschen liegt bei
3,4 µV (31 kSPS). Der Messstreifen zeigt also höchstens einen kleinen Buckel; die Piezofolie käme rechnerisch auf
etwa 60:1. Bei einem Knicklauf-Federdruckgewehr kommt der Schlag des Kolbens als Störung hinzu, er liegt zeitlich
beim Druckanstieg. Alle Zahlen sind Überschläge mit geschätzter Wandstärke.

## Bedienhinweise, die sich aus der Schaltung ergeben

- **Akku ist Pflicht.** Ohne Akku läuft das Gerät am USB nicht stabil (der Lader schaltet bei kleiner Last ab).
- **Zum Programmieren einschalten**, zum Laden ausschalten (sonst beendet der Lader die Ladung nicht).
- **Nie USB anstecken, wenn der Akku verpolt angeschlossen ist** – der Verpolschutz wirkt dann nicht vollständig.
  Polung des Akkusteckers vor dem ersten Anschließen gegen die Platine prüfen (JST-PH-Akkus sind nicht einheitlich belegt).
- Unter etwa 3,6 V Akkuspannung reicht der 3,3-V-Regler für Funk-Sendespitzen nicht mehr.

## Offene Punkte und Risiken

- Firmware `firmware/lite/` übersetzt, ist aber auf Hardware noch nicht gelaufen.
- Der Piezo-Eingang ist nach Datenblatt und Überschlagsrechnung ausgelegt; Signalhöhe und Vorzeichen zeigt erst der Versuch.
- Kein Überspannungsschutz für Entladungen direkt am Streifenstecker außer den Klemmdioden.
- Die 10-µF-Kondensatoren an den Brückenspeisungen können bei Erschütterung mikrofonisch wirken.

- Zeitauflösung: schnelle Anteile über etwa 8–16 kHz sieht dieses Gerät nicht. Liegt die gemessene Anstiegszeit
  nahe an der Einschwingzeit des Wandlers, war das Signal schneller als das Gerät.
- Ob der ESP32 den Takt sauber genug liefert und 31–62 kHz Abholrate zuverlässig schafft, ist nicht belegt.
- Funk und USB sitzen wenige Zentimeter neben Mikrovolt-Signalen.
- Drehwinkel und Mittelpunkte in der Bestückungsdatei sind aus Bauteildaten abgeleitet, nicht am Aufbau bestätigt.
  In der Bestückungsansicht von JLCPCB zur Bestellung am 16.11.2026 geprüft, ohne Befund (siehe `BESTELLUNG.md`).
