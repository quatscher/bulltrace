[English](README.md) · **Deutsch**

# BullTrace

[![Lizenz: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Lizenz: CERN-OHL-P v2](https://img.shields.io/badge/license-CERN--OHL--P%20v2-blue)](LICENSE-HARDWARE)
![Hardware: KiCad 10](https://img.shields.io/badge/hardware-KiCad%2010-informational)
![MCU: ESP32-S3](https://img.shields.io/badge/MCU-ESP32--S3-informational)

BullTrace ist ein Messgerät für den Druckverlauf in Gewehrläufen. Ein Dehnungsmessstreifen (350 Ω), quer über dem
Patronenlager auf den Lauf geklebt, misst die Aufweitung des Laufs beim Schuss; daraus entsteht eine
Druck-Zeit-Kurve. Es geht nicht nur um den Spitzendruck, sondern um die ganze Kurve mit Zeitachse und Rohdaten, zum
Abgleich mit einer Innenballistik-Rechnung.

In diesem Repository liegt das ganze Projekt: die Platine (KiCad, aus Python-Skripten erzeugt), die Firmware für
den ESP32-S3 und BullTrace Stand, das Programm für den Laptop am Schießstand. Die Platine heißt BullTrace Lite; sie
hat zwei Kanäle, ist gebaut und hat am Schießstand gemessen, siehe [Stand](#stand). Die ausführlichen Unterlagen
sind vorerst deutsch; die Oberfläche des Standprogramms lässt sich zwischen Deutsch und Englisch umschalten.

![BullTrace Stand, das Programm für den Schießstand: die Kurve von Schuss 19 mit ihren Kennzahlen, daneben die Taste zum Scharfschalten, die Ladung für den nächsten Schuss und die Schussliste mit Pulvermenge, Geschwindigkeit und Spitze](docs/images/range-program.png)

*Das Standprogramm mit Schuss 19 des ersten Messtags, blass dahinter die früheren Schüsse des Tages. Das Bild ist
nachträglich aus der gesicherten Sitzung entstanden.*

## Was es kann

- **Zeichnet jeden Schuss als Kurve auf.** BullTrace Lite (Wandler ADS131M04 mit 24 Bit, ESP32-S3) tastet die
  Brücke des Messstreifens mit 15,6, 31,25 oder 62,5 kSPS ab. Überschreitet das Signal eine eingestellte Schwelle,
  hält das Gerät die 20 ms davor und die 60 ms danach fest.
- **Zeigt die Kurve sofort.** BullTrace Stand, das Programm für den Schießstand, ist eine lokale Seite für Chrome
  oder Edge und braucht weder Installation noch Internet. Es spricht über USB mit der Platine, zeichnet jede Kurve
  gleich nach dem Schuss mit Spitze, Anstiegszeit, Breite bei halber Höhe und Rauschen und schreibt jeden Schuss
  mit den Rohwerten als CSV-Datei.
- **Rechnet die Dehnung in Druck um**, aus den Maßen des Laufs an der Messstelle. Diese Umrechnung ist nicht
  kalibriert, siehe [Grenzen](#grenzen).
- **Ist offen und nachbaubar.** Schaltplan, Platine und Fertigungsdaten werden aus Python-Skripten erzeugt;
  Firmware und Standprogramm liegen in diesem Repository.

## Erster Messtag

Am 4.12.2026 hat BullTrace Lite 25 Schüsse aus einer .223 Rem. aufgezeichnet. Der Bericht steht bei Bullistics:
**[Erster Messtag mit BullTrace: 25 Druckkurven aus einer .223 Rem.](https://bullistics.net/de/ratgeber/artikel/bulltrace-erster-messtag-223-rem)**

| | |
|---|---|
| ![Ein Schießtisch mit einem Gewehr auf dem Zweibein, von dessen Lauf ein weißes Kabel über den Tisch läuft, einem kleinen Radar auf einem Stativ, einem Laptop im Hintergrund und links einem Tablet mit dem Bild einer Scheibe](docs/images/range-setup.jpg) | ![3D-Bild der Platine BullTrace Lite r2 schräg von oben: rechts das ESP32-S3-Modul, daneben der Wandler, drei Taster und am vorderen Rand die Lötflächen der Stecker für Kanal 1, Kanal 2 und den Piezo-Eingang](docs/images/board-lite-r2-render.jpg) |
| *Der Stand am ersten Messtag. Das weiße Kabel kommt vom Messstreifen am Lauf; hinten der Laptop mit dem Standprogramm, neben dem Gewehr das Radar für die Geschwindigkeit, links ein Tablet mit dem Bild einer Trefferkamera.* | *BullTrace Lite r2, ein 3D-Bild aus KiCad, kein Foto. USB-C-Buchse, JST-Stecker und Schiebeschalter haben kein 3D-Modell und erscheinen als blanke Lötflächen.* |
| ![Drei Diagramme nebeneinander, Druck in bar über der Zeit in Millisekunden, je eines für die Pulvermengen 22,0, 23,0 und 24,0 grain mit langen Patronen: kleine Punkte für jede Abtastung der drei Schüsse, durch blasse Linien verbunden, kräftig darüber ihre mittlere Kurve und knapp über deren Scheitel ein Ring für die mittlere Spitze von 2990, 3330 und 4010 bar; die Kurven steigen steil an und fallen binnen einer Millisekunde wieder ab, die Punkte streuen um die Linien](docs/images/long-cartridge-traces.png) | ![Diagramm Spitzendruck in bar über der Geschwindigkeit in m/s: die sieben Serien als Punkte mit Streubalken, dahinter grau eine Linie mit Band für gedruckte Ladedaten; die Linie läuft über fünf der Punkte und unter den beiden stärksten langen Serien](docs/images/printed-data-check.png) |
| *Drei der vier Serien mit langen Patronen vom ersten Messtag, in bar umgerechnet, je Pulvermenge in grain ein Feld. Punkte: jede Abtastung der drei Schüsse, ungeglättet, im Abstand von 32 µs. Kräftig: das Mittel der drei Schüsse, jeder vorher über 160 µs geglättet. Ring: das Mittel der drei Spitzen, jede aus den ungeglätteten Werten gelesen.* | *Alle sieben Serien des Tages, lange und kurze Patronen, neben gedruckten Ladedaten mit Druckangabe. Die Linie dieser Daten liegt im Mittel 4 % über den Messwerten, siehe [Grenzen](#grenzen).* |

Beide Diagramme zeigen die Messungen dieses Artikels und sind englisch beschriftet. Der Artikel zeichnet die
geglätteten Kurven aller sieben Serien; das linke Diagramm hier zeigt drei Serien mit langen Patronen und dazu die
einzelnen Abtastwerte hinter den Linien. Die Punkte streuen um die Linien, weil die Messkette an diesem Tag rauschte
(rund 12 µV je Abtastung, hier etwa 130 bar) und weil sich die Schüsse einer Serie unterscheiden. Das war mehr
Rauschen als erwartet. Am Schreibtisch hat sich als Ursache der SPI-Takt gezeigt, mit dem die Firmware den Wandler
auslas; mit der Firmware, die jetzt im Repo liegt, zeigt die Platine dort 3,7 µV (siehe
[lite/README.md](lite/README.md)). Ein Messtag mit dieser Firmware steht noch aus.
Der Ring steht über dem Scheitel der kräftigen Linie, weil das Glätten die
Kuppe einer Kurve abflacht, hier um 3 bis 4 %. Die Spitze eines Schusses wird deshalb nicht von der geglätteten Kurve
abgelesen: Sie ist der Scheitel einer Ausgleichskurve durch die ungeglätteten Werte um die Spitze (siehe „Wie die
Spitze gelesen wird" in [stand/README.md](stand/README.md)). Der höchste Einzelwert läge wegen des Rauschens zu hoch.
Die Ladungen gehören zu diesem einen Gewehr an diesem einen Tag und sind keine Ladeempfehlung.

## Stand

| Teil | Ordner | Stand |
|---|---|---|
| **Platine:** BullTrace Lite r2 (ADS131M04 + ESP32-S3, zwei Kanäle, Versuchseingang für eine Piezofolie) | `lite/` | Gebaut (zwei bestückte Platinen von JLCPCB, geliefert am 27.11.2026) und in Betrieb genommen. Am ersten Messtag am 4.12.2026 benutzt, siehe [Erster Messtag](#erster-messtag); dort trug nur Kanal 1 einen Messstreifen, Kanal 2 und der Piezo-Eingang waren nicht angeschlossen. Versorgt wurde die Platine bisher nur über USB; ein Akku war noch nie angeschlossen. |
| **Firmware** | `firmware/lite/` | Am Messtag wurde mit dem Stand 2026-11-28.3 gemessen. Im Repo liegt der Stand 2026-12-19.3-versatz: Er liest den Wandler mit einem langsameren SPI-Takt aus (Rauschen von Kanal 1 am Schreibtisch 3,7 statt 8,9 µV bei 31,25 kSPS, 6 statt 22 µV bei 62,5 kSPS), enthält die nach dem Messtag geänderte Auslösung und kann Kanal 1 und 2 versetzt am selben Streifen abtasten (ein Versuch, siehe [lite/VERSETZTE-KANAELE.md](lite/VERSETZTE-KANAELE.md)). An einer Platine am Schreibtisch mit 570 Probeaufnahmen geprüft; an einem Messtag noch nicht benutzt. |
| **Standprogramm:** BullTrace Stand | `stand/` | Am ersten Messtag benutzt (33 Aufnahmen in einer Sitzung). Ladung und Geschwindigkeit wurden dabei nicht eingetragen; der Druck in bar ist nachträglich gerechnet. |

Die Unterlagen in `lite/` und `stand/` sind am 15.12.2026 auf den Stand nach dem ersten Messtag gebracht worden;
am 19.12.2026 kam der Befund zum Rauschen dazu.
[lite/README.md](lite/README.md) führt unter „Was geprüft ist und was nicht" auf, was am Gerät geprüft ist. Noch
nicht geprüft sind Kanal 2 und der Kalibriersprung mit einem Streifen am Lauf, der Piezo-Eingang mit Sensor,
Akkubetrieb und Laden, die Taster, die nach dem Messtag geänderte Auslösung über den Streifen und die versetzten
Kanäle mit Streifen.

### Der frühere große Entwurf

Ihren Namen hat BullTrace Lite neben einem früheren, größeren Entwurf bekommen: Brückenverstärker INA849, Filter,
ADS8866 mit 16 Bit, Teensy 4.1 und ESP32-S3. Schaltplan und Platine waren fertig und gegen die Datenblätter geprüft,
gebaut und gemessen wurde er nie, eine Firmware gibt es nicht. Er wird derzeit nicht weiterentwickelt und liegt nicht
mehr auf `main`, sondern auf dem Zweig [`full-design`](https://github.com/quatscher/bulltrace/tree/full-design); das
Tag `full-design-2026-12-15` bezeichnet den letzten Stand von `main` mit beiden Entwürfen.

## Wo was steht

| Ordner | Inhalt |
|---|---|
| `lite/` | BullTrace Lite: Schaltplan und Platine (KiCad 10), [Beschreibung, Prüfungen, Inbetriebnahme](lite/README.md), [Bestellung bei JLCPCB und Einkaufsliste](lite/BESTELLUNG.md), [Messstreifen ankleben und anschließen](lite/MESSSTREIFEN.md) ([English](lite/MESSSTREIFEN.en.md)) |
| `firmware/lite/` | Firmware für BullTrace Lite (PlatformIO, Arduino-ESP32) und `tools/bt.py` zum Bedienen über USB |
| `stand/` | BullTrace Stand, das [Programm für den Schießstand](stand/README.md): eine lokale Seite für Chrome oder Edge, spricht über USB mit der Platine, zeigt jede Kurve sofort und schreibt jeden Schuss als CSV-Datei |
| `gen/` | Python-Skripte, aus denen Schaltplan, Platine und Fertigungsdaten erzeugt werden |
| `docs/images/` | die Bilder dieser Seite |

## Schaltplan und Platine werden erzeugt

Die KiCad-Dateien sind Ausgaben. Geändert wird die Beschreibung in `gen/`, danach wird neu erzeugt; von Hand
geänderte `.kicad_sch`- und `.kicad_pcb`-Dateien werden beim nächsten Lauf überschrieben. Die Schaltung steht in
`gen/design_lite.py` und `gen/design_lite_adc.py`, die Platine (Maße, Platzierung, Netzklassen, Bestückungsdruck) in
`gen/pcb_lite.py`.

Gebraucht werden KiCad 10 (bringt ein eigenes Python und `kicad-cli` mit), Python 3 und für das Routing Java und
Freerouting 1.9.0. Freerouting liegt nicht im Repository: `freerouting-1.9.0.jar` von
<https://github.com/freerouting/freerouting/releases/tag/v1.9.0> laden und als `freerouting.jar` in den
Wurzelordner legen (SHA-256 `9084a4888937a7f31f857ecc12aa7a37407f51160e4d2892dff9c9bb47ae3102`).

Die Pfade unten gelten für Windows mit Git Bash; `kicad-cli` liegt dort unter
`C:\Program Files\KiCad\10.0\bin\kicad-cli.exe`.

```bash
python gen/build_lite.py                      # Schaltplan nach lite/, Prüfungen, PDF nach build/lite/
KP="/c/Program Files/KiCad/10.0/bin/python.exe"
"$KP" gen/pcb_lite.py place                   # Platine, Footprints, Netze, Massefläche auf Innenlage 1
"$KP" gen/pcb_lite.py stitch                  # Massepads durchkontaktieren (vor dem Routing)
"$KP" gen/pcb_lite.py route 30                # Freerouting, routet bei offenen Verbindungen nach
"$KP" gen/pcb_lite.py clean                   # Leiterbahnstummel entfernen
"$KP" gen/pcb_lite.py finish                  # Kupferflächen, Bezeichner, Massefläche unten, füllen
kicad-cli pcb drc lite/bulltrace_lite.kicad_pcb --severity-all --schematic-parity --output build/lite/drc.rpt
python gen/jlc_lite.py                        # Gerber-Archiv, Stückliste und Bestückungsdatei nach build/lite/
```

`gen/build_lite.py` prüft nach dem Schreiben vier Dinge: jeder Pin eines Symbols hat eine Lötfläche, die von KiCad
ausgegebene Netzliste stimmt mit der Beschreibung überein, kein Netz hat nur einen Anschluss, und der ERC meldet
nichts. Ziel für die Platine: DRC ohne Befund, nichts unverbunden, Schaltplan und Platine stimmen überein.

Ändert sich nur ein Bauteilwert, überträgt `gen/pcb_lite.py values` ihn in die fertige Platine, ohne neu zu
routen; `gen/pcb_lite.py labels` erneuert nur den Bestückungsdruck. Die gebauten Platinen sind r2:
Änderungen an der Platine gehören in eine neue Revision.

### Was beim Routing zu beachten ist

- Freerouting schließt Massepins nicht an die Massefläche an und führt keine breiten Leiterbahnen an Bauteile mit
  feinem Raster. Deshalb kommt `stitch` vor dem Routing, und breite Netze dürfen nicht an solchen Pins enden.
- Freerouting arbeitet nicht bei jedem Lauf gleich. `gen/route.py` routet bis zu dreimal nach, wenn Verbindungen
  offen bleiben, und sichert nach jedem Durchlauf. Bleibt ein Netz offen, sitzen seine Bauteile meist zu weit von
  einem Pin mit feinem Raster: in `placement()` in `gen/pcb_lite.py` näher heranrücken.
- Aus demselben Grund ergeben zwei Läufe nie dieselbe Platine. Die Datei im Repository ist die Platine, die gebaut
  wurde (r2); ein neuer Lauf ab `place` ergibt eine andere Verdrahtung und kann eine Verbindung offen lassen, also
  mit dem DRC prüfen.
- Eine Sperrfläche für Kupfer in der Platine lässt Freerouting beim Einlesen hängen. Sperrflächen kommen deshalb
  erst nach dem Routing dazu.
- Die ineinander verschränkten Datenleitungen der USB-C-Buchse werden vor dem Routing von Hand gelegt
  (`usb_hand_tracks()` in `gen/pcb_lite.py`, mit Lagen relativ zu den Lötflächen der Buchse).

## Firmware und Programm für den Schießstand

```bash
pio run -d firmware/lite -e lite -t upload                 # übersetzen und über USB-C aufspielen
python firmware/lite/tools/bt.py COM6 status selftest      # mit der Platine sprechen (braucht pyserial)
python firmware/lite/tools/bt.py COM6 -o schuss.csv arm:60 # scharf schalten, bis 60 s warten, Aufnahme speichern
node stand/test/test_core.js                               # Tests des Standprogramms
```

`platformio.ini` legt die Plattform auf `espressif32@8.0.0` fest, weil die Firmware die Datenrahmen direkt an der
SPI-Hardware abholt und sich dabei auf das Verhalten dieser Treiberversion verlässt.

Das Standprogramm braucht weder Installation noch Internet: `stand/starten.bat` öffnet es in Chrome oder Edge.
Ohne Platine lässt es sich mit „Ohne Gerät ausprobieren" ansehen. Die Sprache der Oberfläche wird oben rechts mit
DE | EN umgeschaltet; beim ersten Start ist sie Deutsch, wenn der Browser Deutsch unter seinen Sprachen führt.

## Grenzen

Die Umrechnung von Dehnung in Druck (siehe „Waffe und Druckrechnung" in [stand/README.md](stand/README.md)) ist
nicht kalibriert. Sie rechnet den Lauf als dickwandiges Rohr und setzt zwei eigene Abschätzungen dazu (Längszug,
Anteil der Hülse). Für den ersten Messtag ruhen die Zahlen in bar außerdem auf zwei Werten, die angesetzt und nicht
gemessen sind: dem Innendurchmesser des Patronenlagers aus der Maßzeichnung der Patrone und dem üblichen Kennwert
(k-Faktor) des Messstreifens. Weicht einer davon ab, verschieben sich alle Zahlen gemeinsam.

Nach dem Messtag wurden die Zahlen an gedruckten Ladedaten mit Druckangabe geprüft: Für die gemessenen
Geschwindigkeiten liegt die Linie dieser Daten im Mittel 4 % über den Werten von BullTrace. Weil ein einzelnes
Pulver neben dieser Linie liegen kann, bestätigt der Vergleich die Größenordnung und nicht mehr: Der wahre Druck
kann knapp ein Zehntel unter der Anzeige oder bis zu einem Fünftel darüber liegen. Einzelheiten stehen im
[Artikel](https://bullistics.net/de/ratgeber/artikel/bulltrace-erster-messtag-223-rem). Dasselbe steht im Hinweistext des
Standprogramms und in `stand/README.md`.

Die Werte ersetzen keine Beschussprüfung und sind kein Grund, eine Ladung über veröffentlichte Ladedaten hinaus zu
steigern.

## Sicherheit

- Munition herzustellen und zu verschießen kann zu schweren Verletzungen, zum Tod und zu erheblichen Sachschäden
  führen.
- BullTrace ist ein unkalibriertes Selbstbaugerät. Seine Werte sind weder eine Sicherheitsfreigabe noch eine
  Ladeempfehlung und nie die alleinige Grundlage für eine Ladung.
- Nur veröffentlichte Ladedaten verwenden und in deren Grenzen bleiben.

Für Gerät, Firmware und Programme gibt es keine Gewährleistung, siehe [Lizenz](#lizenz).

## Bullistics

BullTrace entstand neben [Bullistics](https://bullistics.net), einer Software zur Ladungsentwicklung und
Innenballistik für Wiederlader. Den ersten Messtag mit BullTrace beschreibt dieser Artikel:
[Erster Messtag mit BullTrace: 25 Druckkurven aus einer .223 Rem.](https://bullistics.net/de/ratgeber/artikel/bulltrace-erster-messtag-223-rem)
([English](https://bullistics.net/guides/articles/bulltrace-first-range-day-223-rem)).

BullTrace läuft ohne Bullistics. Eine Anbindung für Nutzer von Bullistics gibt es derzeit nicht.

## Lizenz

Copyright (c) 2026 chris (https://github.com/quatscher). Bauplan, Firmware und Messprogramm von BullTrace sind offen:
die Software unter der MIT-Lizenz, die Hardware (Schaltplan, Platine, Stückliste) unter CERN-OHL-P v2.

- Firmware, Standprogramm und Skripte (`firmware/`, `stand/`, `gen/`): MIT-Lizenz, siehe [LICENSE](LICENSE).
- Schaltplan, Platine und Stückliste (`lite/`): CERN Open Hardware Licence Version 2 – Permissive (CERN-OHL-P v2),
  siehe [LICENSE-HARDWARE](LICENSE-HARDWARE). Ohne Gewährleistung, auch nicht für Marktgängigkeit oder Eignung für
  einen bestimmten Zweck.
- `stand/vendor/` enthält Fremdbestandteile unter ihren eigenen Lizenzen: Chart.js (MIT) und die Schriften
  Bricolage Grotesque, DM Sans und JetBrains Mono (OFL-1.1). Die Lizenztexte liegen dabei. Die Papierstruktur
  `paper-grain.svg` im selben Ordner ist kein Fremdbestandteil und steht unter der MIT-Lizenz.
- Die Bilder in `docs/images/` stehen unter CC BY 4.0, siehe [docs/images/LICENSE.md](docs/images/LICENSE.md).
- Die Namen Bullistics und BullTrace und die zugehörigen Zeichen sind von den Lizenzen nicht erfasst. Bullistics
  ist als Marke angemeldet.

Quelle der Hardware-Unterlagen (Source Location im Sinne der CERN-OHL-P): https://github.com/quatscher/bulltrace
