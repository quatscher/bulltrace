# BullTrace Lite – vereinfachte Testplatine

Zweck: mit möglichst wenig Elektronik echte Druckkurven am Lauf aufnehmen (Patronenlager und Mündung gleichzeitig)
und dabei klären, ob dieser einfache Aufbau für den Abgleich mit der Ballistik-Simulation genügt.
Stand 19.12.2026 (Platine r2 mit Versuchseingang für eine Piezofolie): zwei bestückte Platinen von JLCPCB sind seit
dem 27.11.2026 da. Beide sind am USB in Betrieb genommen: Rechner, Wandler, Takt und die Aufnahmekette arbeiten
(siehe „Erste Inbetriebnahme"). Am ersten Messtag (4.12.2026) hat Platine 2 mit einem Messstreifen an Kanal 1 am
Lauf 25 Schüsse .223 Rem. aufgezeichnet, versorgt nur über USB. Die Ursache des Rauschens an Kanal 1 ist seit dem
18.12.2026 bekannt: der SPI-Takt der Firmware. Die Fassung 2026-12-19.3-versatz liest langsamer aus und ist an
Platine 1 am Schreibtisch geprüft (siehe „Ursache des Rauschens an Kanal 1"). **Noch nicht geprüft: Kanal 2 und der
Kalibriersprung mit einem Streifen am Lauf, der Piezo-Eingang mit Sensor, Akkubetrieb und Laden, die Taster, die
geänderte Auslösung über den Streifen.**
Die ganze Liste steht unter „Was geprüft ist und was nicht".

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
  etwa 125:1 bei 62 kSPS. Das ist rund zehnmal schlechter als beim großen Entwurf (nicht gebaut, Zweig `full-design`), für einen ersten Abgleich aber brauchbar.
- Der Wandler hat nur eine interne Referenz. Kanal 2 misst deshalb die Brückenspannung 1 mit; die Firmware teilt
  Signal durch Speisung. Die Brückenspannung 2 wird seit r2 nicht mehr gemessen (Kanal 3 gehört der Piezofolie);
  die Firmware rechnet für Kanal 2 mit der Brückenspannung 1. Damit beide gleich sind, trägt die Speisung 2 dieselbe
  Last wie der Messteiler an Speisung 1 (R38/R39, 4 kΩ; ohne sie wäre sie 3,2 % höher). Restfehler durch Toleranzen
  der Widerstände und des Streifens: etwa 0,2 %; er zeigt sich im Kalibriersprung von Kanal 2.
- Das Datenblatt widerspricht sich bei 64 kSPS (eine Tabelle nennt 32 kSPS als Maximum). Am Aufbau geprüft:
  62,5 kSPS laufen (siehe „Erste Inbetriebnahme").

## Was die Firmware können muss (umgesetzt in `firmware/lite/`)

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
- t = 0 in der Aufnahme ist bis zur Firmware 2026-11-28.3 die dritte Abtastung in Folge über der Schwelle, nicht
  der erste Anstieg. Ab der Fassung 2026-12-04 ist es die erste Abtastung über der Schwelle (siehe unten).

Die Korrekturen aus dieser Prüfung sind übersetzt und mit ERC/DRC geprüft, aber nicht noch einmal unabhängig gegengelesen.

## Erster Funktionstest am Luftgewehr (Überschlag, nicht gemessen)

Ein Luftgewehr eignet sich, um Kleben, Verkabelung, Auslösung und Datenausgabe zu üben, nicht für eine
Druckmessung: Bei etwa 100 bar sind rund 10 µε und etwa 9 µV an der Brücke zu erwarten, das Rauschen liegt bei
3,4 µV (31 kSPS). Der Messstreifen zeigt also höchstens einen kleinen Buckel; die Piezofolie käme rechnerisch auf
etwa 60:1. Bei einem Knicklauf-Federdruckgewehr kommt der Schlag des Kolbens als Störung hinzu, er liegt zeitlich
beim Druckanstieg. Alle Zahlen sind Überschläge mit geschätzter Wandstärke.

Nachtrag 15.12.2026: Die 3,4 µV sind der Datenblattwert. Am ersten Messtag rauschte Kanal 1 mit Streifen mit rund
12 µV; bleibt es dabei, geht ein Signal von 9 µV im Rauschen unter.

## Erste Inbetriebnahme (27.11.2026)

Beide bestückten Platinen, nur am USB eines PC, ohne Akku, ohne Messstreifen und ohne Folie.
Bedient mit `firmware/lite/tools/bt.py` (z. B. `bt.py COM6 status selftest`; eine Aufnahme speichern:
`bt.py COM6 -o schuss.csv arm:60`). Die Tabelle zeigt die erste Platine; die zweite steht darunter.

**Gefundener Fehler in der Firmware (behoben):** In SPI-Modus 1 zieht der ESP32 CS gleichzeitig mit der ersten
Taktflanke nach unten. Der Wandler braucht CS mindestens 16 ns vorher und verpasste deshalb den ersten Takt.
Folge: Alle gelesenen Worte kamen um ein Bit nach rechts versetzt an (Statuswort `028780` statt `050F00`), jede
Prüfsumme war falsch, und kein Befehl erreichte den Wandler (er lief mit seiner Grundeinstellung, 3906 Abtastungen
je Sekunde). Um ein Bit zurückgeschoben stimmten Prüfsumme und Messwerte, die Platine war also in Ordnung.
Abhilfe: `cs_ena_pretrans = 1` (CS eine Bitdauer vor dem ersten Takt). Ein langsamerer SPI-Takt half nicht.

Gemessen nach der Korrektur:

| Prüfung | Ergebnis | Erwartung |
|---|---|---|
| USB | ESP32 meldet sich, Firmware lässt sich aufspielen | |
| Kennung des Wandlers | 0x2405 | 0x24xx |
| Register MODE, CLOCK, GAIN | lassen sich schreiben und zurücklesen | |
| 15,6 kSPS | Rate 15624,7; keine verspätete Abtastung, keine Prüfsummenfehler | |
| 31,25 kSPS | Rate 31250,5; keine verspätete Abtastung, keine Prüfsummenfehler | |
| 62,5 kSPS | Rate 62500,7; in 3,7 Millionen Rahmen keine verspätete Abtastung (größter Abstand 22 µs), keine Prüfsummenfehler | 62 500 |
| Piezokanal, Ruhepegel | −0,38 mV | wenige mV |
| Piezokanal, Rauschen | 11,2 / 20,4 / 74 µV bei 15,6 / 31,25 / 62,5 kSPS | 21 / 75 µV (Datenblatt, 31 / 62 kSPS) |
| Brückenspeisung 1 ohne Streifen | 2,245 V | 2,24 V (gerechnet; mit Streifen 1,85 V) |
| Brückenkanäle ohne Streifen | Vollausschlag −37,5 mV | so erwartet (Eingang offen) |
| Versorgung am USB ohne Akku | 4,14–4,15 V, stabil | |
| Aufnahme bei 31,25 kSPS (scharf, Auslösung auf Rauschen des Piezokanals) | 2500 Abtastungen, `rate_ist` 31250,0, `verloren` 0, `late` 0, `rahmenfehler` 0 | |
| Aufnahme bei 62,5 kSPS (ebenso) | 5000 Abtastungen, `rate_ist` 62500,0, `verloren` 0, `late` 0, `rahmenfehler` 0 | |

**Zweite Platine** (gleiche Firmware, gleiche Prüfungen): Kennung 0x2405, Register in Ordnung, alle drei Raten
ohne verspätete Abtastung und ohne Prüfsummenfehler (Raten 15624,3 / 31249,4 / 62499,4), Piezokanal Ruhepegel
−0,24 mV, Rauschen 12,5 / 22,7 / 76,8 µV, Brückenspeisung ohne Streifen 2,241 V, Versorgung 4,20 V,
Probeaufnahme bei 31,25 kSPS sauber. Die Unterschiede zur ersten Platine liegen im Rahmen der Bauteiltoleranzen.

Eine leere Platine startet in einer Endlosschleife neu (`invalid header`), ihr USB-Anschluss verschwindet dabei
immer wieder kurz. Das Aufspielen gelang trotzdem ohne Tastendruck; schlägt es fehl: BOOT halten, RESET kurz
drücken, BOOT loslassen.

Befunde:

- **62,5 kSPS wurden zunächst nicht gehalten** (nur etwa 42 800 Abtastungen je Sekunde), und bei 31,25 kSPS kam
  etwa eine Abtastung je Sekunde verspätet, während einer Datenausgabe über USB deutlich mehr. Gemessen mit dem
  Befehl `perf`: Der SPI-Treiber brauchte je Rahmen 20,3 µs (höchstens 42 µs), die Auswertung 2,5 µs; bei 62,5 kSPS
  stehen 16 µs zur Verfügung. Abhilfe: Die Datenrahmen werden jetzt direkt an der SPI-Hardware abgeholt
  (`frameFast()`), der Treiber stellt nur noch ein und überträgt die seltenen Registerzugriffe. Danach 9,3 µs je
  Rahmen (höchstens 13 µs), und bei allen drei Raten keine verspätete Abtastung mehr, auch nicht während einer
  Datenausgabe. Jeder Rahmen wird weiterhin über seine Prüfsumme geprüft.
- Der Wandler puffert zwei Abtastungen (Datenblatt 8.5.1.9.1). Bei einem Abstand über drei Abtastperioden ist
  sicher eine verloren, zwischen zwei und drei Perioden dann, wenn schon die vorige verspätet abgeholt wurde.
  `late` zählt ab 1,5 Perioden und ist damit eine Vorwarnung; ob in einer Aufnahme etwas fehlt, zeigt `verloren`.

**Nach der Code-Prüfung vom 27.11.2026 geändert** (an diesem Tag nur übersetzt; am 28.11.2026 auf beide Platinen
aufgespielt und nachgemessen, siehe den Nachtrag unter dieser Liste):

- Das Warten auf die nächste Abtastung hat eine Zeitgrenze von 50 ms. Vorher blieben `reg`, `init` und das
  Umschalten der Rate ohne Antwort, wenn der Wandler keine Abtastungen lieferte, also genau im Fehlerfall.
- Die Zähler setzt der Aufnahme-Task selbst zurück (vorher vom anderen Prozessorkern aus, was vereinzelt falsche
  `perf`-Werte ergeben konnte).
- `init` setzt auch die rote LED neu; `reg` zeigt den tatsächlich verwendeten Laufzeitausgleich; `perf` misst
  die Rate über die tatsächlich verstrichene Zeit; die Hilfe nennt die Befehle zur Fehlersuche.
- Beide Änderungen am Aufnahme-Task liegen im Messpfad. Beim nächsten Aufspielen prüfen: `selftest` und `perf`
  bei allen drei Raten (erwartet wie in der Tabelle: `rahmen_us` etwa 9,3, keine verspätete Abtastung).
- `tools/bt.py` liest eine Aufnahme jetzt bis `# ende` statt bis zum Ablauf einer festen Zeit, speichert mit `-o`
  nur die Zeilen der Aufnahme und entschärft das Gerät, wenn kein Schuss kam. Geprüft am 27.11.2026 mit einer
  nachgebildeten Schnittstelle, am 28.11.2026 an Platine 2.
- **Betrieb am USB ohne Akku funktioniert** in diesem Aufbau. Ob die Brückenkanäle dabei so ruhig sind wie am
  Akku, ist nicht gemessen (ohne Streifen nicht prüfbar).

Nachtrag: Am 28.11.2026 sind die Änderungen an beiden Platinen nachgemessen worden. Platine 1: `selftest` und `perf`
bei allen drei Raten ohne Befund. Platine 2: `selftest`, `perf` und 40 Probeaufnahmen mit `bt.py`. Am selben Tag
kam die Fassung 2026-11-28.3 dazu (das Gerät schweigt während der Aufnahme, eine Warnung gibt es erst ab zwei
Abtastperioden; beschrieben in `stand/README.md`). Sie ist seither auf beiden Platinen und war die Firmware des
ersten Messtags.

Am 27.11.2026 noch nicht geprüft: Brückenkanäle mit Streifen (Rauschen, Abgleich), Kalibriersprung, Akku und Laden,
Taster und LEDs, der 8-MHz-Takt am Oszilloskop. Was davon seither geprüft ist, steht unter „Was geprüft ist und was
nicht".

## Programm für den Schießstand

`stand/` enthält ein Programm zum Bedienen am Stand: scharf schalten, Kurve sofort sehen, Ladung und
Geschwindigkeit eintragen, jede Aufnahme sichern. Es ist eine lokale Seite für Chrome oder Edge (Start mit
`stand/starten.bat`), braucht kein Internet und spricht über USB direkt mit der Platine. Beschreibung und
Dateiformat: `stand/README.md`. Stand 15.12.2026: seit dem 28.11.2026 an Platine 1 über USB geprüft, am ersten
Messtag (4.12.2026) mit Platine 2 benutzt.

## Bedienhinweise, die sich aus der Schaltung ergeben

Messstreifen ankleben und anschließen (Belegung von J3/J4, Vorgehen, Prüfwerte): `lite/MESSSTREIFEN.md`.

- **Akku empfohlen, am USB allein läuft das Gerät aber auch** (am Aufbau geprüft, siehe oben). Ohne Akku ist der
  Ladebaustein die einzige Quelle (höchstens 400 mA); unter etwa 40 mA Last schaltet er ab und wieder ein.
  Die Lade-LEDs zeigen ohne Akku keinen sinnvollen Zustand. Bisher lief das Gerät nur so, auch am ersten Messtag;
  ein Akku war noch nie angeschlossen. Die Hinweise zum Akku in dieser Liste folgen aus der Schaltung und sind
  nicht erprobt.
- **Zum Programmieren einschalten**, zum Laden ausschalten (sonst beendet der Lader die Ladung nicht).
- **Nie USB anstecken, wenn der Akku verpolt angeschlossen ist** – der Verpolschutz wirkt dann nicht vollständig.
  Polung des Akkusteckers vor dem ersten Anschließen gegen die Platine prüfen (JST-PH-Akkus sind nicht einheitlich belegt).
- Unter etwa 3,6 V Akkuspannung reicht der 3,3-V-Regler für Funk-Sendespitzen nicht mehr.

## Durchsicht durch einen Kollegen und Rauschen am ersten Messtag (Nachtrag 13.12.2026)

Ein Kollege aus der Elektronik hat Schaltplan und Platine r2 am 27.11.2026 durchgesehen. Seine Punkte:

- **Der Schaltplan ist anstrengend zu lesen.** Er wird von einem Skript erzeugt und verbindet über Netznamen statt
  über gezeichnete Leitungen. Das betrifft die Lesbarkeit, nicht die Funktion.
- **Die analogen Paare (AIN-P und AIN-N je Kanal) sind nicht eng und parallel geführt.** An der Platine
  nachgemessen: zwischen Eingangsfilter und Wandler laufen die beiden Leitungen eines Kanals 12 bis 22 mm weit und
  liegen im Mittel 1,0 bis 1,5 mm auseinander, stellenweise 3,5 mm. Davor kommen sie aus verschiedenen Richtungen,
  eine vom Stecker, die andere von den Ergänzungswiderständen der Brücke.
- Sein Urteil: für einen Test reicht es, solange das Nutzsignal deutlich über dem Rauschen liegt.

Was der erste Messtag dazu zeigt (4.12.2026, Platine 2, Firmware 2026-11-28.3, 31,25 kSPS, ein Streifen an Kanal 1,
Kanal 2 und Piezo-Eingang nicht angeschlossen, Versorgung nur über USB vom Laptop, kein Akku; 33 Aufnahmen, davon
25 Schüsse .223 Rem.):

- Keine Aufnahme hat verlorene oder verspätete Abtastungen oder Rahmenfehler.
- Kanal 1 rauscht im Vorlauf mit 11,9 µV (Median; 10,0 bis 16,1 µV). Das ist das 3,5-Fache des Datenblattwerts
  des Wandlers (3,4 µV). Es ist keine Drift; etwa ein Viertel der Rauschleistung liegt unter 1 kHz, der Rest ist
  gleichmäßig über die Bandbreite verteilt.
- Der Piezokanal rauschte dabei wie am Schreibtisch (21,9 µV gegen 22,7 µV). Wandler und Takt sind also nicht
  schlechter geworden; das Mehr an Rauschen sitzt im Brückenkanal.
- Die Spitzen der 25 Schüsse liegen bei 212 bis 396 µV an der Brücke, erwartet waren 0,7 mV. Der
  Signal-Rausch-Abstand an der Spitze ist damit 17:1 bis 35:1 statt der gerechneten 200:1.

(Seit dem 18.12.2026 ist die Ursache bekannt, siehe den nächsten Abschnitt. Der folgende Absatz gibt den Stand vom
13.12. wieder.) Woher das zusätzliche Rauschen kommt, ist nicht geklärt. In Frage kommen das Kabel zum Streifen, die Führung der
Paare auf der Platine und Einstreuung von USB und Rechner. Der Versuch, der Platine und Kabel trennt, steht noch
aus: ein Widerstand von 350 Ω direkt an J3 (zwischen Pin 1 und Pin 2) statt Kabel und Streifen. Rauscht Kanal 1
dann wie im Datenblatt, liegt es an Kabel oder Streifen; bleibt es bei rund 12 µV, liegt es an der Platine.

Vorgemerkt für eine nächste Revision: die Paare eng und parallel führen, die Ergänzungswiderstände direkt an den
Stecker setzen. Sollen mehrere Kanäle denselben Streifen messen, müssen ihre Eingänge so gleich wie möglich aufgebaut
sein (siehe [VERSETZTE-KANAELE.md](VERSETZTE-KANAELE.md)).

## Ursache des Rauschens an Kanal 1: der SPI-Takt (Nachtrag 18.12.2026)

Das zusätzliche Rauschen kommt nicht von Kabel, Streifen oder Leiterbahnführung, sondern vom Abholen der Daten. Die
Firmware las den Wandler mit 20 MHz aus. Das ist das Fünffache seiner Modulatorfrequenz (fMOD = Takt / 2 = 4 MHz), und
Frequenzen bei ganzen Vielfachen von fMOD falten ins Nutzband (Datenblatt, Abschnitt 8.3.7). Der Start jedes Rahmens
schwankt gegenüber dem Wandlertakt um etwa ±0,1 µs; so wird aus der Einstreuung Rauschen. Es zählt nicht nur der
SPI-Takt selbst, sondern auch seine unteren Oberwellen: 13,3 und 6,7 MHz stören über die dritte (40 und 20 MHz).

Gemessen am 18.12.2026 an Platine 1 am Schreibtisch (loser 350-Ω-Streifen an J3, Versorgung über USB) mit einer
Probe-Firmware, die einzelne Größen per Befehl umstellt:

- **Eingänge im Wandler kurzgeschlossen:** beide Brückenkanäle rauschen gleich, 3,5 µV bei 31,25 kSPS und 5,5 µV bei
  62,5 kSPS. Das sind die Werte des Datenblatts; die Störung kommt also über die Eingangspins.
- **Zeitpunkt des Abholens in Schritten von 12,5 ns verschoben:** Der Ruhepegel von Kanal 1 springt zwischen zwei
  Werten, die 18 µV auseinanderliegen, mit einer Periode von 50 ns (eine Bitdauer bei 20 MHz).
- **SPI-Takt umgestellt** (Kanal 1 mit Streifen, 31,25 kSPS):

| SPI-Takt (80 MHz / Teiler) | 20 MHz (4) | 16 MHz (5) | 13,3 MHz (6) | 11,4 MHz (7) | 10 MHz (8) | 8,9 MHz (9) | 8 MHz (10) | 7,3 MHz (11) | 6,7 MHz (12) | 6,2 MHz (13) |
|---|---|---|---|---|---|---|---|---|---|---|
| Vielfaches von fMOD | 5 | 4 | 3,3 | 2,9 | 2,5 | 2,2 | 2 | 1,8 | 1,7 | 1,5 |
| Rauschen | 8,9 µV | 12,5 µV | 7,4 µV | 3,7 µV | 3,8 µV | 3,7 µV | 13,8 µV | 3,9 µV | 10,6 µV | 3,9 µV |

- **Aufnahmen** (je 30, 31,25 kSPS): mit 20 MHz 10,7 µV, mit 10 MHz 3,8 µV. Der Fehler, mit dem die Spitze eines
  Schusses von 290 µV gelesen wird, sinkt von 4,7 auf 2,6 µV (1,6 % auf 0,9 %). Der Kalibriersprung stimmt weiter
  (0,28 % neben dem Sollwert), keine Übertragungsfehler, keine verlorenen oder verspäteten Abtastungen, auch nicht
  mit versetzten Kanälen.
- **15,6 kSPS:** 6,0 µV mit 20 MHz, 2,6 µV mit 11,4 MHz.
- **62,5 kSPS:** 22 µV mit 20 MHz. Mit 11,4 MHz sind es 6,0 µV, aber der Rahmen von 144 Bit dauert dann 12,6 statt
  7,2 µs, und zusammen mit der Auswertung reichen die 16 µs je Abtastung nicht: Rund jede zehnte Abtastung ging
  verloren. Bei dieser Rate sendet der Wandler deshalb 16-Bit-Worte (Rahmen von 96 Bit, siehe unten).
- **Ausgeschlossen** (alles gemessen): die Messung der Brückenspannung, der Kalibriertransistor, der offene
  Nachbarkanal, die Hauptschleife der Firmware. Ein Gleichstrommodell der Masselagen ergibt für beide Kanäle
  denselben, viel zu kleinen Fehler (rund 3 µV je 100 mA).

Die Firmware `2026-12-19.3-versatz` liest deshalb bei allen drei Raten mit 11,4 MHz (80 MHz / 7) aus; ein anderer
Teiler, dessen Takt oder dritte oder fünfte Oberwelle auf ein Vielfaches von fMOD fiele, lässt sich nicht übersetzen. Bei 62,5 kSPS
stellt sie den Wandler dazu auf 16-Bit-Worte um; er schneidet dann die unteren 8 Bit ab. Die Werte stehen in den
Dateien weiter in µV, bei 62,5 kSPS in Stufen von 1,14 µV (Kanal 1 und 2) gegen 6 µV Rauschen; die Kopfzeile der
Aufnahme nennt `wortbreite=16` oder `wortbreite=24`. Seit dem 19.12.2026 läuft die Fassung auf Platine 1 und ist
dort geprüft (Streifen an J3, USB):

| | 15,6 kSPS | 31,25 kSPS | 62,5 kSPS |
|---|---|---|---|
| Rauschen Kanal 1 (Selbsttest), vorher | 6,0 µV | 8,9 µV | 22 µV |
| Rauschen Kanal 1 (Selbsttest), jetzt | 2,6 µV | 3,7 bis 3,8 µV | 6,0 bis 6,2 µV |
| Datenblatt des Wandlers | – | 3,4 µV | 5,6 µV |
| Zeit je Abtastung (`perf`: Rahmen + Auswertung) | 14,5 + 2,8 µs von 64 µs | 14,6 + 2,7 µs von 32 µs | 10,0 + 2,4 µs von 16 µs |
| Probeaufnahmen mit dieser Fassung | 30 | 60, dazu 60 mit versetzten Kanälen | 210, dazu 210 mit versetzten Kanälen |

- In keiner der 570 Aufnahmen gibt es verlorene oder verspätete Abtastungen, Rahmen- oder Registerfehler (ebenso in
  je 570 Aufnahmen mit den beiden Vorfassungen vom 19.12. und in den 510 mit der Fassung vom 18.12., die bei
  62,5 kSPS noch mit 20 MHz las). `selftest` zeigt bei allen
  drei Raten keine Übertragungsfehler, auch nicht in 40 Selbsttests bei 62,5 kSPS mit versetzten Kanälen.
- Mehrfaches Umschalten zwischen den Raten und ein Neustart des Wandlers bei 62,5 kSPS laufen ohne Registerfehler.
  Der Kalibriersprung liegt bei 31,25 und 62,5 kSPS 0,3 % neben dem Sollwert; `versatztest` misst bei 62,5 kSPS
  −7,98 µs bei einem Soll von −8,00 µs.
- Aus 100 Aufnahmen bei 31,25 kSPS: Rauschen 3,9 µV, Fehler der Spitzenlesung bei 290 µV 2,5 µV (0,9 %).
- Nebenwirkung: Der Piezokanal rauscht bei 31,25 kSPS mit 24,7 statt 20,7 µV, bei 15,6 kSPS mit 13,2 statt 11,6 µV
  und bei 62,5 kSPS mit 78 statt 75 µV. Das ist bei allen langsameren SPI-Takten so (10 MHz: 24,3 µV), die Ursache
  ist nicht geklärt.

Nicht gemessen: Kanal 2 mit dem neuen Takt (mit 20 MHz rauschte er mit demselben Streifen mit 4,7 µV), Platine 2, ein
Streifen am Lauf mit langem Kabel. Dass die 11,9 µV des ersten Messtags dieselbe Ursache haben, liegt nahe (gleiche
Firmware-Einstellung, gleiche Größe); nachgemessen ist es nicht. Warum die Einstreuung Kanal 1 stärker trifft als
Kanal 2, ist offen.

## Firmware 2026-12-04: Auslösung nach dem ersten Messtag geändert (noch nicht am Gerät geprüft)

Am Messtag haben nicht nur Schüsse ausgelöst. Von den 33 Aufnahmen sind 25 Schüsse, 6 elektrische Störspitzen und
2 stammen vom Hantieren an der Waffe. Nach jeder Aufnahme ist das Gerät nicht mehr scharf: sechs Schüsse blieben
deshalb ohne Aufnahme, vier nach einer Störspitze, zwei nach dem Hantieren.

Die Firmware 2026-11-28.3 löste aus, sobald Kanal 1 an drei Abtastungen in Folge um mehr als die Schwelle (100 µV)
vom Ruhepegel abwich, gleich in welche Richtung. Die Fassung 2026-12-04 ändert das für die Messstreifen:

- Es zählt nur noch die Richtung der Dehnung (der Rohwert fällt unter den Ruhepegel, siehe „Vorzeichen" oben).
- Die Schwelle muss 0,3 ms lang in Folge überschritten sein: 5, 10 oder 19 Abtastungen bei 15,6, 31,25 oder
  62,5 kSPS.
- t = 0 ist die erste Abtastung dieser Folge, nicht mehr die, bei der die Folge lang genug war.
- Der Piezo-Eingang löst wie bisher nach drei Abtastungen in beide Richtungen aus (nur wenn `pzthr` gesetzt ist).

Nachgerechnet an den 33 Aufnahmen des Messtags (31,25 kSPS, Schwelle 100 µV; die Regel ist dafür in einem Skript
nachgebildet, es lief nicht die Firmware selbst):

- Die sechs Störspitzen liegen 3 bis 8 Abtastungen über der Schwelle, vier davon in der Gegenrichtung. Keine würde
  mehr auslösen.
- Alle 25 Schüsse liegen 16 Abtastungen oder länger über der Schwelle und lösen aus. t = 0 liegt bei ihnen ein bis
  zwei Abtastungen (0,03 bis 0,06 ms) früher als bisher.
- Die beiden Aufnahmen vom Hantieren lösen weiterhin aus: dabei liegt wirklich Dehnung am Lauf an.
- Der Abstand ist nicht groß: 8 Abtastungen bei der längsten Störspitze, 10 als Grenze, 16 beim kürzesten Schuss.
  Das sind die Zahlen eines Tages mit einer Waffe und einer Patrone.

**Stand:** Welche Platine welche Fassung trägt und was damit geprüft ist, steht in der Tabelle unten (Zeile
„Firmware"). Gemessen wurde am 4.12.2026 mit 2026-11-28.3; das ist der Stand von `firmware/lite/src/main.cpp` vor dem
Commit zur Fassung 2026-12-04. Nach dem Aufspielen: `selftest` und `perf` bei allen drei Abtastraten, dann
Probeaufnahmen.

## Was geprüft ist und was nicht (Stand 19.12.2026)

| Gegenstand | Stand |
|---|---|
| Rechner, Wandler, Takt, Aufnahmekette bei 15,6, 31,25 und 62,5 kSPS | an beiden Platinen am Schreibtisch geprüft (27. und 28.11.2026) |
| Kanal 1 mit Messstreifen am Lauf | am ersten Messtag mit Platine 2 benutzt: 33 Aufnahmen in gut anderthalb Stunden, davon 25 Schüsse, keine mit verlorenen oder verspäteten Abtastungen. Brückenspannung 1,845 V (gerechnet 1,85 V), Ruhepegel −4,61 bis −4,71 mV (Messbereich ±37,5 mV) |
| Rauschen von Kanal 1 mit Streifen | 11,9 µV statt der 3,4 µV des Datenblatts. Nachtrag 18.12.2026: Ursache ist der SPI-Takt von 20 MHz; mit 11,4 MHz am Schreibtisch 3,7 µV (siehe „Ursache des Rauschens an Kanal 1") |
| Kalibriersprung | am 18. und 19.12.2026 mit einem losen Streifen an J3 am Schreibtisch ausgeführt: 0,3 % neben dem Sollwert. Mit einem Streifen am Lauf noch nie |
| Kanal 2 | am Lauf noch nie benutzt. Am Schreibtisch am 18.12.2026 mit einem losen Streifen gemessen: 4,7 µV bei 31,25 kSPS, noch mit dem SPI-Takt von 20 MHz; mit dem neuen Takt nicht gemessen |
| Piezo-Eingang | noch nie mit einer Folie benutzt; ohne Folie liegen Ruhepegel und Rauschen wie erwartet |
| Versorgung | bisher nur über USB, auch am Messtag (4,15 bis 4,19 V). Ein Akku war noch nie angeschlossen: Akkubetrieb, Laden und Verpolschutz sind ungeprüft |
| Taster (BOOT, RESET, Bedientaster) | noch nicht benutzt: scharf geschaltet wurde über das Programm, das Aufspielen gelang ohne Tastendruck |
| LEDs | Die grüne Lade-LED (D2) und die grüne LED „scharf" (D3) leuchten. Die rote LED D4 leuchtet nur, wenn der Wandler nicht antwortet, und ist deshalb nicht bestätigt; die rote Lade-LED D1 lässt sich ohne Akku nicht prüfen |
| 8-MHz-Takt | nicht am Oszilloskop gemessen |
| Firmware | 2026-11-28.3 war die des Messtags und ist auf Platine 2. Auf Platine 1 ist seit dem 16.12.2026 der Versuchsstand `2026-12-16-versatz`; er enthält die Auslösung der Fassung 2026-12-04. Selbsttest, `perf` und Probeaufnahmen bei allen drei Abtastraten sind damit in Ordnung, ausgelöst über den Piezokanal. Die Auslösung über den Streifen ist weiter ungeprüft. Seit dem 19.12.2026 trägt Platine 1 die Fassung `2026-12-19.3-versatz` mit dem langsameren SPI-Takt und 16-Bit-Worten bei 62,5 kSPS; Selbsttest, `perf` und 570 Probeaufnahmen bei allen drei Raten sind damit in Ordnung (siehe „Ursache des Rauschens an Kanal 1") |
| Versetzte Kanäle (`versatz`) | Versatz im Wandler an Platine 1 gemessen, mit Messstreifen noch nicht erprobt: [VERSETZTE-KANAELE.md](VERSETZTE-KANAELE.md) |

## Offene Punkte und Risiken

- Firmware `firmware/lite/` läuft auf der Platine bei allen drei Abtastraten (siehe „Erste Inbetriebnahme"),
  am Schreibtisch nur über Minuten geprüft, am Messtag über gut anderthalb Stunden bei 31,25 kSPS benutzt. Das gilt
  für die Fassung 2026-11-28.3; die Fassung 2026-12-04 mit der geänderten Auslösung ist noch nicht am Gerät geprüft.
- Der Piezo-Eingang ist nach Datenblatt und Überschlagsrechnung ausgelegt; Signalhöhe und Vorzeichen zeigt erst der Versuch.
- Kein Überspannungsschutz für Entladungen direkt am Streifenstecker außer den Klemmdioden.
- Die 10-µF-Kondensatoren an den Brückenspeisungen können bei Erschütterung mikrofonisch wirken.

- Zeitauflösung: schnelle Anteile über etwa 8–16 kHz sieht dieses Gerät nicht. Liegt die gemessene Anstiegszeit
  nahe an der Einschwingzeit des Wandlers, war das Signal schneller als das Gerät.
- Der ESP32 holt auch bei 62,5 kSPS jede Abtastung rechtzeitig ab. Ob sein Takt sauber genug ist, sollte das
  Rauschen der Brückenkanäle mit Streifen zeigen. Kanal 1 rauschte am Messtag mit Streifen 3,5-mal so stark wie im
  Datenblatt, der Piezokanal am selben Wandler und Takt dabei wie am Schreibtisch. Das spricht gegen den Takt als
  Ursache. Nachtrag 18.12.2026: Es war der SPI-Takt beim Abholen (siehe „Ursache des Rauschens an Kanal 1").
- Funk und USB sitzen wenige Zentimeter neben Mikrovolt-Signalen.
- Drehwinkel und Mittelpunkte in der Bestückungsdatei sind aus Bauteildaten abgeleitet und wurden in der
  Bestückungsansicht von JLCPCB am 16.11.2026 geprüft (siehe `BESTELLUNG.md`).
  Bestätigt, soweit die Funktion es zeigt: U1–U7, J1 und D2 (USB, Versorgung, Wandler, Piezo-Verstärker und
  die grüne Lade-LED arbeiten auf beiden gelieferten Platinen), seit dem Messtag auf Platine 2 außerdem der Stecker
  J3 und die Brücke von Kanal 1 (Brückenspannung und Ruhepegel wie gerechnet, die Klemmdiode D5 stört dabei nicht)
  und die grüne LED D3. Noch nicht bestätigt: D1, D4, die Taster, Q1 (Verpolschutz am Akku), Q2 und Q3
  (Kalibriersprung), D6, D7 und die Stecker J2, J4 und J5.
