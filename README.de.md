[English](README.md) · **Deutsch**

# BullTrace

> [!NOTE]
> Dieser Zweig bewahrt den großen Entwurf von BullTrace (INA849, ADS8866, Teensy 4.1) auf dem Stand vom 15.12.2026,
> zusammen mit allem, was damals im Repository lag. Der Entwurf ist gezeichnet und geprüft, aber nie gebaut worden
> und wird derzeit nicht weiterentwickelt. Gebaut und am Schießstand benutzt ist BullTrace Lite; dessen aktueller
> Stand liegt auf [`main`](https://github.com/quatscher/bulltrace).

[![Lizenz: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Lizenz: CERN-OHL-P v2](https://img.shields.io/badge/license-CERN--OHL--P%20v2-blue)](LICENSE-HARDWARE)
![Hardware: KiCad 10](https://img.shields.io/badge/hardware-KiCad%2010-informational)
![MCU: ESP32-S3](https://img.shields.io/badge/MCU-ESP32--S3-informational)

BullTrace ist ein Messgerät für den Druckverlauf in Gewehrläufen. Ein Dehnungsmessstreifen (350 Ω), quer über dem
Patronenlager auf den Lauf geklebt, misst die Aufweitung des Laufs beim Schuss; daraus entsteht eine
Druck-Zeit-Kurve. Es geht nicht nur um den Spitzendruck, sondern um die ganze Kurve mit Zeitachse und Rohdaten, zum
Abgleich mit einer Innenballistik-Rechnung.

In diesem Repository liegt das ganze Projekt: die Platinen (KiCad, aus Python-Skripten erzeugt), die Firmware für
den ESP32-S3 und BullTrace Stand, das Programm für den Laptop am Schießstand. Es gibt zwei Varianten: BullTrace
Lite, eine vereinfachte Platine mit zwei Kanälen, die gebaut ist und am Schießstand gemessen hat, und den großen
Entwurf, der gezeichnet und geprüft, aber nicht gebaut ist; siehe [Stand](#stand). Die ausführlichen Unterlagen sind
vorerst deutsch, ebenso die Oberfläche des Standprogramms.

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
- **Ist offen und nachbaubar.** Schaltpläne, Platinen und Fertigungsdaten werden aus Python-Skripten erzeugt;
  Firmware und Standprogramm liegen in diesem Repository.

## Erster Messtag

Am 4.12.2026 hat BullTrace Lite 25 Schüsse aus einer .223 Rem. aufgezeichnet. Der Bericht steht bei Bullistics:
**[Erster Messtag mit BullTrace: 25 Druckkurven aus einer .223 Rem.](https://bullistics.net/de/ratgeber/artikel/bulltrace-erster-messtag-223-rem)**

| | |
|---|---|
| ![Ein Schießtisch mit einem Gewehr auf dem Zweibein, von dessen Lauf ein weißes Kabel über den Tisch läuft, einem kleinen Radar auf einem Stativ, einem Laptop im Hintergrund und links einem Tablet mit dem Bild einer Scheibe](docs/images/range-setup.jpg) | ![3D-Bild der Platine BullTrace Lite r2 schräg von oben: rechts das ESP32-S3-Modul, daneben der Wandler, drei Taster und am vorderen Rand die Lötflächen der Stecker für Kanal 1, Kanal 2 und den Piezo-Eingang](docs/images/board-lite-r2-render.jpg) |
| *Der Stand am ersten Messtag. Das weiße Kabel kommt vom Messstreifen am Lauf; hinten der Laptop mit dem Standprogramm, neben dem Gewehr das Radar für die Geschwindigkeit, links ein Tablet mit dem Bild einer Trefferkamera.* | *BullTrace Lite r2, ein 3D-Bild aus KiCad, kein Foto. USB-C-Buchse, JST-Stecker und Schiebeschalter haben kein 3D-Modell und erscheinen als blanke Lötflächen.* |
| ![Zwei Diagramme Druck in bar über der Zeit in Millisekunden, oben die langen, unten die kurzen Patronen: die mittleren Kurven steigen steil auf Spitzen zwischen etwa 2600 und 4000 bar, mit jeder Pulverstufe höher, und fallen binnen einer Millisekunde wieder ab](docs/images/mean-curves.png) | ![Diagramm Spitzendruck in bar über der Geschwindigkeit in m/s: die sieben Serien als Punkte mit Streubalken, dahinter grau eine Linie mit Band für gedruckte Ladedaten; die Linie läuft etwas über den meisten Punkten](docs/images/printed-data-check.png) |
| *Die mittlere Kurve jeder der sieben Serien des ersten Messtags, in bar umgerechnet: oben die langen, unten die kurzen Patronen. Die Zahlen sind die Pulvermengen in grain.* | *Dieselben Serien neben gedruckten Ladedaten mit Druckangabe. Die Linie dieser Daten liegt im Mittel 8 % über den Messwerten, siehe [Grenzen](#grenzen).* |

Beide Diagramme zeigen die Daten dieses Artikels und sind englisch beschriftet. Die Ladungen gehören zu diesem einen
Gewehr an diesem einen Tag und sind keine Ladeempfehlung.

## Stand

| Teil | Ordner | Stand |
|---|---|---|
| **BullTrace Lite**, die vereinfachte Testplatine (ADS131M04 + ESP32-S3, zwei Kanäle, Versuchseingang für eine Piezofolie) | `lite/`, `firmware/lite/`, `stand/` | Platine r2 gebaut (zwei bestückte Platinen von JLCPCB, geliefert am 27.11.2026) und in Betrieb genommen, Firmware und Programm für den Schießstand vorhanden. Erster Messtag am 4.12.2026, siehe [Erster Messtag](#erster-messtag). Die Firmware im Repo hat den Stand 2026-12-04 (Auslösung nach dem Messtag geändert): übersetzt, aber noch nicht am Gerät geprüft; gemessen wurde mit 2026-11-28.3. |
| **BullTrace**, der große Entwurf (Brückenverstärker INA849, Filter, ADS8866 mit 16 Bit, Teensy 4.1, ESP32-S3) | `pressure_trace/`, `gen/design.py` | Schaltplan und Platine sind fertig und gegen die Datenblätter geprüft. **Nicht gebaut, nicht gemessen, keine Firmware.** |

Die Unterlagen in `lite/` und `stand/` haben den Stand vom 28.11.2026, also vor dem ersten Messtag. Was dort als
„noch nicht geprüft" steht, ist seither nicht nachgeführt. Nachgetragen sind in `lite/README.md` die Durchsicht
durch einen Kollegen, das Rauschen am Messtag und die geänderte Auslösung der Firmware 2026-12-04, in
`stand/README.md` und `lite/MESSSTREIFEN.md` je ein kurzer Hinweis zum Stand nach dem Messtag.

## Wo was steht

| Ordner | Inhalt |
|---|---|
| `lite/` | BullTrace Lite: Schaltplan und Platine (KiCad 10), [Beschreibung, Prüfungen, Inbetriebnahme](lite/README.md), [Bestellung bei JLCPCB und Einkaufsliste](lite/BESTELLUNG.md), [Messstreifen ankleben und anschließen](lite/MESSSTREIFEN.md) ([English](lite/MESSSTREIFEN.en.md)) |
| `firmware/lite/` | Firmware für BullTrace Lite (PlatformIO, Arduino-ESP32) und `tools/bt.py` zum Bedienen über USB |
| `stand/` | BullTrace Stand, das [Programm für den Schießstand](stand/README.md): eine lokale Seite für Chrome oder Edge, spricht über USB mit der Platine, zeigt jede Kurve sofort und schreibt jeden Schuss als CSV-Datei |
| `pressure_trace/` | der große Entwurf: Schaltplan und Platine (KiCad 10), [Beschreibung](pressure_trace/README.md) |
| `gen/` | Python-Skripte, aus denen Schaltpläne, Platinen und Fertigungsdaten beider Varianten erzeugt werden |
| `sim/` | [Simulation der Analogkette](sim/README.md) des großen Entwurfs mit ngspice |
| `bom/` | Stückliste des großen Entwurfs |

## Schaltplan und Platine werden erzeugt

Die KiCad-Dateien sind Ausgaben. Geändert wird die Beschreibung in `gen/`, danach wird neu erzeugt; von Hand
geänderte `.kicad_sch`- und `.kicad_pcb`-Dateien werden beim nächsten Lauf überschrieben.

Gebraucht werden KiCad 10 (bringt ein eigenes Python und `kicad-cli` mit), Python 3 und für das Routing Java und
Freerouting 1.9.0. Freerouting liegt nicht im Repository: `freerouting-1.9.0.jar` von
<https://github.com/freerouting/freerouting/releases/tag/v1.9.0> laden und als `freerouting.jar` in den
Wurzelordner legen (SHA-256 `9084a4888937a7f31f857ecc12aa7a37407f51160e4d2892dff9c9bb47ae3102`).

Die Pfade unten gelten für Windows mit Git Bash; `kicad-cli` liegt dort unter
`C:\Program Files\KiCad\10.0\bin\kicad-cli.exe`.

### BullTrace Lite

```bash
python gen/build_lite.py                      # Schaltplan nach lite/, Prüfungen, PDF nach build/lite/
KP="/c/Program Files/KiCad/10.0/bin/python.exe"
"$KP" gen/pcb_lite.py place                   # Platine, Footprints, Netze, Massefläche auf Innenlage 1
"$KP" gen/pcb_lite.py stitch                  # Massepads durchkontaktieren (vor dem Routing)
"$KP" gen/pcb_lite.py route 30                # Freerouting, routet bei offenen Verbindungen nach
"$KP" gen/pcb_lite.py clean                   # Leiterbahnstummel entfernen
"$KP" gen/pcb_lite.py finish                  # Kupferflächen, Bezeichner, Massefläche unten, füllen
python gen/jlc_lite.py                        # Gerber-Archiv, Stückliste und Bestückungsdatei nach build/lite/
```

Ändert sich nur ein Bauteilwert, überträgt `gen/pcb_lite.py values` ihn in die fertige Platine, ohne neu zu
routen; `gen/pcb_lite.py labels` erneuert nur den Bestückungsdruck. Die gebauten Platinen sind r2:
Änderungen an der Platine gehören in eine neue Revision.

### Großer Entwurf

```bash
python gen/build.py         # Schaltplan nach pressure_trace/, Prüfungen, Ausgaben nach build/ und bom/
KP="/c/Program Files/KiCad/10.0/bin/python.exe"
"$KP" gen/pcb.py            # Platine 120 x 80 mm mit 4 Lagen, Footprints, Netze, Masseflächen auf Innenlage 1
"$KP" gen/post.py stitch    # Massepins an die Massefläche (vor dem Routing)
"$KP" gen/route.py 30       # Freerouting (öffnet ein Fenster, braucht etwa 5 Minuten, schließt sich selbst)
"$KP" gen/post.py finish    # einige Leiterbahnen von Hand, Kupferflächen an den Wandlern, Masse unten, füllen
kicad-cli pcb drc pressure_trace/pressure_trace.kicad_pcb --severity-all --schematic-parity --output build/drc.rpt
python gen/jlc.py           # nach sauberem DRC und dem Export von Gerber- und Bohrdaten: Stückliste und Bestückungsdatei
```

`gen/build.py` und `gen/build_lite.py` prüfen nach dem Schreiben vier Dinge: jeder Pin eines Symbols hat eine
Lötfläche, die von KiCad ausgegebene Netzliste stimmt mit der Beschreibung überein, kein Netz hat nur einen
Anschluss, und der ERC meldet nichts. Ziel für die Platine: DRC ohne Befund, nichts unverbunden, Schaltplan und
Platine stimmen überein.

### Was beim Routing zu beachten ist

- Freerouting schließt Massepins nicht an die Massefläche an und führt keine breiten Leiterbahnen an Bauteile mit
  feinem Raster. Deshalb kommt `stitch` vor dem Routing, und breite Netze dürfen nicht an solchen Pins enden.
- Freerouting arbeitet nicht bei jedem Lauf gleich. `gen/route.py` routet bis zu dreimal nach, wenn Verbindungen
  offen bleiben, und sichert nach jedem Durchlauf. Bleibt ein Netz offen, sitzen seine Bauteile meist zu weit von
  einem Pin mit feinem Raster: in `gen/placement.py` näher heranrücken.
- Eine Sperrfläche für Kupfer in der Platine lässt Freerouting beim Einlesen hängen. Sperrflächen kommen deshalb
  erst nach dem Routing dazu.
- Die ineinander verschränkten Datenleitungen der USB-C-Buchse werden vor dem Routing von Hand gelegt.
- `gen/post.py` setzt einige Leiterbahnen mit festen Koordinaten (am TPS61088 und am SET-Pin des LT3094). Ändert
  sich die Platzierung dort, gleich nach `stitch` mit einem DRC prüfen.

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
Ohne Platine lässt es sich mit „Ohne Gerät ausprobieren" ansehen.

## Grenzen

Die Umrechnung von Dehnung in Druck (siehe „Waffe und Druckrechnung" in [stand/README.md](stand/README.md)) ist
nicht kalibriert. Sie rechnet den Lauf als dickwandiges Rohr und setzt zwei eigene Abschätzungen dazu (Längszug,
Anteil der Hülse). Für den ersten Messtag ruhen die Zahlen in bar außerdem auf zwei Werten, die angesetzt und nicht
gemessen sind: dem Innendurchmesser des Patronenlagers aus der Maßzeichnung der Patrone und dem üblichen Kennwert
(k-Faktor) des Messstreifens. Weicht einer davon ab, verschieben sich alle Zahlen gemeinsam.

Nach dem Messtag wurden die Zahlen an gedruckten Ladedaten mit Druckangabe geprüft: Für die gemessenen
Geschwindigkeiten liegt die Linie dieser Daten im Mittel 8 % über den Werten von BullTrace. Weil ein einzelnes
Pulver neben dieser Linie liegen kann, bestätigt der Vergleich die Größenordnung und nicht mehr: Der wahre Druck
kann ein wenig unter der Anzeige oder bis zu einem Viertel darüber liegen. Einzelheiten stehen im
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

- Firmware, Standprogramm und Skripte (`firmware/`, `stand/`, `gen/`, `sim/`): MIT-Lizenz, siehe [LICENSE](LICENSE).
- Schaltpläne, Platinen und Stücklisten (`pressure_trace/`, `lite/`, `bom/`): CERN Open Hardware Licence
  Version 2 – Permissive (CERN-OHL-P v2), siehe [LICENSE-HARDWARE](LICENSE-HARDWARE). Ohne Gewährleistung, auch
  nicht für Marktgängigkeit oder Eignung für einen bestimmten Zweck.
- `stand/vendor/` enthält Fremdbestandteile unter ihren eigenen Lizenzen: Chart.js (MIT) und die Schriften
  Bricolage Grotesque, DM Sans und JetBrains Mono (OFL-1.1). Die Lizenztexte liegen dabei. Die Papierstruktur
  `paper-grain.svg` im selben Ordner ist kein Fremdbestandteil und steht unter der MIT-Lizenz.
- Die Bilder in `docs/images/` stehen unter CC BY 4.0, siehe [docs/images/LICENSE.md](docs/images/LICENSE.md).
- Die Namen Bullistics und BullTrace und die zugehörigen Zeichen sind von den Lizenzen nicht erfasst. Bullistics
  ist als Marke angemeldet.

Quelle der Hardware-Unterlagen (Source Location im Sinne der CERN-OHL-P): https://github.com/quatscher/bulltrace
