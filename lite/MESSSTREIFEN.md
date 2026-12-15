[English](MESSSTREIFEN.en.md) · **Deutsch**

# Messstreifen ankleben und anschließen

Für BullTrace Lite r2 und Folien-Messstreifen mit 350 Ω (z. B. BF350-3AA mit angelöteten Lackdrähten).

Woher die Angaben stammen: Die Belegung der Stecker ist aus dem Platinenentwurf ausgelesen (`gen/design_lite.py`,
Platinendatei). Das Kleben folgt dem üblichen Vorgehen für Folien-Messstreifen mit Sekundenkleber. Die Zahlen zum
erwarteten Signal sind eigene Abschätzungen.

**Stand 15.12.2026:** Nach dieser Anleitung ist bisher ein Streifen auf einen Lauf geklebt und an Kanal 1
angeschlossen worden; am 4.12.2026 sind damit 25 Schüsse .223 Rem. aufgezeichnet worden. Brückenspannung (1,845 V)
und Ruhepegel (−4,6 bis −4,7 mV über den ganzen Tag) lagen dabei wie unter „Prüfen" erwartet. Zwei Dinge trafen
nicht zu:

- Kanal 1 rauschte in den Aufnahmen mit rund 12 µV statt der unten genannten 3,4 µV. Die Ursache ist nicht geklärt
  (siehe „Durchsicht durch einen Kollegen und Rauschen am ersten Messtag" in [README.md](README.md)). Die Grenze
  von 7 µV aus der Tabelle unter „Wenn etwas nicht stimmt" hat dieser Aufbau also nicht eingehalten; auswertbar
  waren die Kurven trotzdem.
- Die Spitzen lagen bei 212 bis 396 µV an der Brücke; abgeschätzt waren vorher 0,7 mV.

Der Kalibriersprung ist mit angeschlossenem Streifen noch nie ausgeführt worden; was unten dazu steht, ist nicht
erprobt. Der Text der Anleitung ab hier ist seit dem 28.11.2026 unverändert.

## Reihenfolge

Nicht gleich an den Lauf. Jeder Schritt prüft etwas, das sich am Lauf nur mühsam finden ließe:

1. Kabel mit Stecker fertig machen.
2. Einen Streifen zur Übung auf ein Stück Flachstahl oder ein Stahllineal kleben, anschließen, prüfen, biegen.
3. Erst dann den Streifen an den Lauf kleben.

## Was du brauchst

- Messstreifen 350 Ω, dazu zwei oder drei als Reserve (beim Kleben geht leicht einer verloren)
- Sekundenkleber, dünnflüssig und frisch (Cyanacrylat; ein angebrochenes altes Fläschchen bindet schlecht ab)
- Schleifpapier Körnung 320 bis 400
- Isopropanol oder Aceton, fusselfreie Tücher oder Wattestäbchen
- durchsichtiges Klebeband (zum Aufnehmen und Ausrichten des Streifens)
- ein Stück Teflon- oder Backpapierfolie zum Andrücken
- Kaptonband zum Isolieren und Abdecken
- Kabel: zwei Adern und ein Schirm, dünn und biegsam, höchstens etwa 1 m. Ein verdrilltes Adernpaar aus einem
  Netzwerkkabel geht für den Anfang auch; hat das Kabel eine Folie oder ein Geflecht, ist das der Schirm.
- JST-PH-Stecker, 3-polig, Raster 2,0 mm
- Lötkolben mit feiner Spitze, Lötzinn, Pinzette, Lupe
- Multimeter
- Bügelmessschraube für den Außendurchmesser

## Stecker und Kabel

Die Streifen kommen an **J3 (Aufdruck „KANAL 1")** und **J4 („KANAL 2")**. Blick von oben auf die Platine, die
Öffnungen der Stecker zeigen zu dir:

```
        KANAL 1
     ┌───────────┐
     │  1  2  3  │
     └───────────┘
        links → rechts
```

| Stift | Bedeutung | Was dort hinkommt |
|---|---|---|
| 1 (links) | Speisung der Brücke | ein Draht des Streifens |
| 2 (Mitte) | Signal | der andere Draht des Streifens |
| 3 (rechts) | Masse | der Schirm des Kabels |

- Der Streifen hat keine Polung: Welcher seiner beiden Drähte an 1 und welcher an 2 geht, ist gleich.
- **Der Schirm wird nur an der Platine angeschlossen** (Stift 3). Am Lauf bleibt er offen und wird isoliert; er darf
  den Lauf nicht berühren.
- Bei fertig gecrimpten Steckerkabeln sind die Farben nicht einheitlich. Es zählt die Lage im Stecker, nicht die
  Farbe. Am besten einstecken und die Adern von links nach rechts beschriften.
- Kontrolle mit dem Multimeter (Durchgangsprüfer, Gerät aus): Stift 3 hat Durchgang zum Testpunkt „GND", Stift 1
  zum Testpunkt „EXC1" (bei Kanal 2: „EXC2").
- Ein Vertauschen der drei Adern kann nichts zerstören: Die Speisung läuft über 200 Ω, die Eingänge sind geschützt.
  Der Selbsttest zeigt den Fehler als „Eingang offen".

## Wo der Streifen hinkommt

- **Über dem Patronenlager**, auf dem Lauf selbst, nicht auf dem Verschlussgehäuse.
- **Ausrichtung: quer.** Der Streifen misst nur in Richtung der feinen Linien seines Gitters. Diese Linien müssen
  rund um den Lauf laufen, also quer zur Laufachse: gemessen wird, wie sich der Lauf im Umfang aufweitet. Beim
  BF350-3AA liegt das Gitter längs der langen Seite der Folie, die lange Seite kommt also quer zum Lauf; mit der Lupe
  nachsehen, bevor du klebst.
- **Lage entlang des Laufs: auf Höhe des Hülsenkörpers**, vor dem dicken Hülsenboden und hinter der Schulter. Dort
  ist die Hülsenwand dünn und der Druck kommt am Lauf an. (Das beschreibt nur, wo der Streifen zwischen Verschluss und
  Mündung sitzt, nicht wie er gedreht ist.)

  ```
  Verschluss                                              Mündung
  ══════════════════════════════════════════════════════════════   Lauf von der Seite
     │ Hülsenboden │      Hülsenkörper      │ Schulter │ Geschoss
                              ┃┃┃
                              ┃┃┃   Streifen: Gitterlinien senkrecht zur Laufachse,
                              ┃┃┃   sie laufen rund um den Lauf
  ══════════════════════════════════════════════════════════════
  ```
- **Frei von allem, was drückt:** nicht unter einer Montage, nicht dort, wo der Schaft anliegt. Auch das Kabel darf
  später nicht zwischen Lauf und Schaft klemmen.
- **Vor dem Kleben messen und aufschreiben** (danach kommt man nicht mehr sauber heran):
  - Außendurchmesser des Laufs genau an der Klebestelle, mit der Bügelmessschraube
  - Abstand der Klebestelle vom Stoßboden
  - dazu aus den Maßen der Patrone: Innendurchmesser des Lagers an dieser Stelle und die Wandstärke der Hülse dort

  Diese vier Werte gehören im Standprogramm in die Felder der Waffe.

## Kleben

Waffe entladen, Verschluss heraus. Der Lauf sollte Zimmertemperatur haben.

1. **Stelle anzeichnen.** Mit Klebeband oder Bleistift zwei Hilfslinien: Lage längs des Laufs und die Mitte des
   Streifens.
2. **Anschleifen.** Eine Fläche von etwa 15 × 15 mm mit Körnung 320 bis 400 kreuzweise mattieren. Am besten hält der
   Kleber auf blankem Stahl. Das hinterlässt eine sichtbare Stelle in der Brünierung, die danach gegen Rost geschützt
   werden muss. Ob Sekundenkleber auf unversehrter, nur entfetteter Brünierung über viele Schüsse hält, weiß ich
   nicht; Lack und Beschichtungen müssen in jedem Fall herunter.
3. **Entfetten.** Mit Isopropanol oder Aceton wischen, immer in eine Richtung, jedes Mal mit einer frischen Stelle
   des Tuchs, bis das Tuch sauber bleibt. Danach die Fläche nicht mehr berühren.
4. **Streifen aufnehmen.** Den Streifen mit der Pinzette am Rand der Folie fassen, nie am Gitter. Mit der Oberseite
   (dort sitzen die Lötpunkte und Drähte) nach oben auf eine saubere Unterlage legen und ein Stück durchsichtiges
   Klebeband darüberlegen, sodass der Streifen daran haftet.
5. **Ausrichten.** Das Klebeband mit dem Streifen auf den Lauf setzen und ausrichten: Gitterlinien rund um den Lauf,
   Mitte auf den Hilfslinien. Die Drähte sollen seitlich wegzeigen.
6. **Aufklappen.** Das Band an einer Seite festlassen und von der anderen Seite so weit abheben, dass der Streifen
   frei liegt und die Klebefläche nach oben zeigt.
7. **Kleber auftragen.** Einen kleinen Tropfen auf die Stelle am Lauf, nicht mehr. Zu viel Kleber ergibt eine dicke,
   weiche Schicht, und der Streifen misst dann zu wenig.
8. **Andrücken.** Das Band in einer Bewegung zurückklappen, sodass der Kleber vor dem Streifen hergeschoben wird.
   Sofort die Teflonfolie darüberlegen und mit dem Daumen fest andrücken, mindestens eine Minute, ohne zu verrutschen.
9. **Band abziehen.** Nach zwei bis drei Minuten flach und langsam abziehen, vom Streifen weg. Hebt sich dabei eine
   Ecke des Streifens, ist er verloren: abschaben, neu schleifen, neuen Streifen nehmen.
10. **Aushärten lassen.** Mindestens eine Stunde vor dem Anlöten, besser über Nacht vor dem ersten Schuss.

## Kabel am Lauf anschließen

1. **Unterlage.** Ein Stück Kaptonband neben den Streifen auf den Lauf kleben. Darauf liegen später die Lötstellen,
   damit kein blanker Draht den Lauf berührt.
2. **Lackdrähte verzinnen.** Die Drähte des Streifens sind lackiert. Die Enden auf 3 bis 4 mm vom Lack befreien: mit
   einem Tropfen Lötzinn an heißer Spitze (etwa 380 bis 400 °C), bis der Lack aufschwimmt, oder vorsichtig mit feinem
   Schleifpapier. Nicht am Draht ziehen; die Lötpunkte am Streifen reißen leicht ab.
3. **Anlöten.** Die beiden Adern des Kabels verzinnen und je einen Draht des Streifens anlöten. Kurz und zügig
   löten.
4. **Zugentlastung.** Das Kabel einige Zentimeter vom Streifen entfernt mit Klebeband oder einem Kabelbinder am Lauf
   festlegen. Die dünnen Drähte dazwischen bleiben in einem lockeren Bogen und tragen keine Last. Der Rückstoß reißt
   sonst die Lötpunkte ab.
5. **Schirm.** Am Lauf kurz abschneiden und isolieren.
6. **Abdecken.** Streifen und Lötstellen mit Kaptonband abdecken, gegen Stöße, Schweiß und Feuchtigkeit.

## Prüfen

Erst mit dem Multimeter, Kabel noch nicht eingesteckt:

| Messung | Erwartet | Wenn nicht |
|---|---|---|
| Widerstand zwischen den beiden Adern | 350 Ω, höchstens 1 bis 2 Ω mehr | viel mehr oder unendlich: Lötstelle oder Draht gerissen; deutlich weniger: Kurzschluss |
| Widerstand von jeder Ader zum blanken Lauf | kein Durchgang (Anzeige „OL", über 20 MΩ) | ein Draht oder eine Lötstelle berührt den Lauf, oder der Kleber isoliert nicht |

Dann einstecken und im Standprogramm unter „Gerät prüfen und einstellen":

| Prüfung | Erwartet |
|---|---|
| Selbsttest, Brückenspannung | etwa 1,85 V (ohne Streifen sind es 2,24 V) |
| Selbsttest, Rauschen des Kanals | etwa 3,4 µV bei 31,25 kSPS; bis zum Doppelten gilt als in Ordnung |
| Selbsttest, Ruhepegel | innerhalb ±20000 µV. Üblich sind einige tausend µV, weil Streifen und Ergänzungswiderstände nicht genau gleich sind; das Gerät zieht den Ruhepegel ab. |
| Kalibriersprung | Abweichung unter 1 % |

Am Übungsstück zusätzlich: scharf schalten und das Blech biegen oder daran klopfen. Es muss eine Aufnahme kommen,
bei Dehnung des Streifens mit Ausschlag nach oben. Am Lauf lässt sich das von Hand nicht erzeugen; dort genügen
Selbsttest und Kalibriersprung.

## Wenn etwas nicht stimmt

| Anzeige | Wahrscheinliche Ursache |
|---|---|
| „Eingang offen, Messwert am Anschlag", Brückenspannung etwa 2,24 V | Streifen nicht im Stromkreis: falsche Stifte, Draht oder Lötstelle gerissen, Stecker nicht ganz eingesteckt |
| Ruhepegel weit außerhalb ±20000 µV | falscher Streifen (120 Ω statt 350 Ω), Streifen beim Kleben überdehnt oder geknickt, schlechte Lötstelle |
| Rauschen deutlich über 7 µV | Schirm nicht angeschlossen, Wackelkontakt, Kabel dicht am Netzteil des Laptops. Laptop zur Probe vom Netzteil trennen. |
| Kalibriersprung weicht um mehr als 1 % ab | Übergangswiderstand im Stecker oder an einer Lötstelle, Streifen mit anderem Widerstand |
| Ruhepegel wandert langsam | Kleber noch nicht ausgehärtet, Lauf wird warm, Feuchtigkeit unter der Abdeckung |
| Durchgang zwischen Ader und Lauf | Lötstelle oder Draht liegt am Lauf an: Kaptonband darunter erneuern |

## Am Schießstand

- **Wärme:** Der Streifen ist für −30 bis 80 °C angegeben, Sekundenkleber wird ab etwa 80 °C weich. Zwischen den
  Schüssen abkühlen lassen; über dem Patronenlager wird der Lauf langsamer warm als weiter vorn.
- **Ruhepegel:** Ein warmer Lauf verschiebt den Ruhepegel. Das ist unkritisch, das Gerät zieht ihn vor jedem Schuss
  neu ab.
- **Vor dem ersten Schuss:** Selbsttest und Kalibriersprung, damit beides mit dem Schuss gespeichert wird.
- **Auslöseschwelle:** Die Grundeinstellung von 100 µV passt. Zur Einordnung: Bei einem Lauf in .308 mit 30 mm
  Außendurchmesser am Lager erwarte ich bei 3500 bar grob 500 bis 600 µV (eigene Abschätzung aus den Formeln in
  `stand/README.md`). Am ersten Messtag (.223 Rem., Spitzen 212 bis 396 µV) haben mit 100 µV auch sechs elektrische
  Störspitzen und zweimal das Hantieren an der Waffe ausgelöst, und sechs Schüsse blieben ohne Aufnahme, weil das
  Gerät danach nicht mehr scharf war. Vor jedem Schuss also nachsehen, ob es noch scharf ist. Die Firmware
  2026-12-04 ändert die Auslösung deshalb (siehe [README.md](README.md)); sie ist noch nicht am Gerät geprüft.
- **Nach dem ersten Schuss:** Steht dort „Aufnahme sauber" und sieht die Kurve nach einem Druckverlauf aus (steiler
  Anstieg, Spitze nach wenigen Zehntel Millisekunden, langsamerer Abfall), sitzt der Streifen. Ein Ausschlag nach
  unten oder nur Zappeln deutet auf eine gelöste Klebung oder einen losen Draht.
- **Kanal 2** (falls belegt) wird genauso geklebt, ebenfalls mit der Messrichtung rund um den Lauf.
