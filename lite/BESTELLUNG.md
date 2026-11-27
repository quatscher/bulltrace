# BullTrace Lite – Bestellung

Stand 27.11.2026 (Platine r2 mit Piezo-Eingang, geliefert). Die Platine kommt fertig bestückt von JLCPCB; zu löten sind nur die
Kabel der Messstreifen und der Piezofolie.

## Stand der Bestellung

- **15.11.2026 bestellt und bezahlt:** 5 Platinen (PCB Prototype), davon 2 bestückt (Standard PCBA). Die 3 übrigen
  Platinen kommen unbestückt mit. Zoll und Einfuhrumsatzsteuer hat JLCPCB bereits bei der Bestellung erhoben.
- **16.11.2026 Bestückung geprüft** („Confirm Parts Placement" in der Bestellübersicht): alle 103 Bauteile als
  bestückt gelistet, 0 unbestückt, Spalte „DFM Results" leer, der Filter „Show Revised Items" zeigt keinen Eintrag
  (die Techniker haben nichts gedreht oder verschoben). Vergrößert über die ganze Platine angesehen: LEDs D1–D4
  Minus links / Plus rechts wie die Netze der Platine (Lötfläche 1 = Kathode links), Pin-1-Punkt von U1–U4, U6, U7
  auf der Dreiecksmarkierung, U5 mit Antenne zum rechten Rand und Pin 1 an der markierten Ecke, J1 und J2 mit
  Öffnung zum linken Rand, J3–J5 zum unteren Rand, SW1–SW4, Q1–Q3 und D5–D7 auf ihren Lötflächen. Kein Fehler
  gefunden. Das ist eine Prüfung am Bild von JLCPCB, nicht an einer gebauten Platine.
- Für eine spätere Bestellung: Ohne Bestätigung fertigt JLCPCB nach Ablauf der Frist (rund 3 Tage) automatisch
  nach dem gezeigten Stand. Fragt JLCPCB wegen der Bohrungen unter U2 oder U5 nach: offen lassen.
- **27.11.2026 geliefert.** Beide bestückten Platinen sind am USB in Betrieb genommen und tragen die Firmware,
  siehe `README.md`, „Erste Inbetriebnahme".

## 1. Platine bei JLCPCB bestellen

Dateien erzeugen (liegen danach in `build/lite/`):

```bash
python gen/jlc_lite.py
```

| Datei | Wofür |
|---|---|
| `bulltrace_lite_gerber.zip` | Fertigungsdaten der Platine |
| `jlcpcb_bom.csv` | Stückliste mit Bestellnummern |
| `jlcpcb_cpl.csv` | Bestückungsdatei (Position und Drehwinkel jedes Bauteils) |

Ablauf auf jlcpcb.com:

1. „Order now" → `bulltrace_lite_gerber.zip` hochladen. Erkannt werden müssen: 4 Lagen, 90 × 50 mm.
2. Einstellungen der Platine: Menge 5, Dicke 1,6 mm, Oberfläche „LeadFree HASL" oder „ENIG", alles andere Standard.
   Bei „Remove Mark" (Bestellnummer auf der Platine) genügt die Standardeinstellung.
3. „PCB Assembly" einschalten: **PCBA Type „Standard"** (das Funkmodul U5 wird in „Economic" nicht bestückt),
   „Top Side", PCBA Qty 2 (ins Feld „Custom Qty" eintippen; 2 bestückte Platinen genügen für den Test),
   **„Confirm Parts Placement: Yes"** wählen und im Fenster dazu „Do not confirm automatically" anhaken.
   „Min via hole size" bleibt auf 0,3 mm (die Platine hat keine kleineren Bohrungen; 0,2 mm kostet rund 37 $ Aufpreis).
4. `jlcpcb_bom.csv` und `jlcpcb_cpl.csv` hochladen. Alle 44 Zeilen müssen als gefunden und lieferbar erscheinen
   und angehakt sein (auch U5).
5. In der Vorschau prüfen, ob die Bauteile richtig herum sitzen (siehe unten), dann bestellen.

**Drehwinkel und Lage prüfen.** Drehwinkel und Mittelpunkte in der Bestückungsdatei sind für jedes Bauteil aus den
Bauteildaten von JLCPCB (EasyEDA-Footprint der bestellten Nummer) abgeleitet. Die Lieferung vom 27.11.2026
bestätigt sie für die Bauteile, deren Funktion bisher geprüft ist (U1–U7, J1, D2; siehe `README.md`).
In der Vorschau von JLCPCB muss bei jedem Bauteil die Markierung für Pin 1 auf der Markierung der Platine liegen und
jedes Bauteil genau auf seinen Lötflächen sitzen. Besonders ansehen: **U1, U2, U3, U4, U6, U7, U5 (Funkmodul, Antenne zeigt zum
rechten Rand), J1 (USB-Buchse, Öffnung zum linken Rand), J2 (Akkustecker, Öffnung zum linken Rand), J3–J5, SW1,
die Leuchtdioden D1–D4 sowie D5–D7 und Q1–Q3 (dreibeinig).** Bei J1 und SW1 sitzen die Lötflächen der Bauteildaten
von JLCPCB bis 0,3 mm neben denen der Platine; das ist in Ordnung, solange die Beinchen auf den Flächen liegen.
Die Platinengröße kann als 90,1 × 50,1 mm angezeigt werden.
Mit „Confirm Parts Placement" kontrollieren das zusätzlich die Techniker von JLCPCB und fragen bei Unklarheit nach.
Sitzt etwas verdreht, lässt es sich in der Vorschau direkt drehen.

**Lagen prüfen.** In der Gerber-Ansicht von JLCPCB müssen 4 Kupferlagen erkannt sein; die erste Innenlage ist die
durchgehende Massefläche (fast vollständig Kupfer).

Den größten Teil der Kosten machen die Bestückung und die Rüstgebühren der Bauteile aus, nicht die Platinen;
dazu kommen Versand und Einfuhrumsatzsteuer. Den genauen Preis zeigt der Warenkorb von JLCPCB.

## 2. Was nicht von JLCPCB kommt

| Was | Anforderung | Beispiel | Hinweis |
|---|---|---|---|
| Messstreifen, 2 Stück + Reserve | 350 Ω, ein Messgitter, Gitterlänge 3–6 mm, für Stahl angepasst | HBK 1-LY11-3/350 oder 1-LY11-6/350 (Zehnerpackung); günstig für erste Versuche: BF350-3AA | Mit vorverdrahteten Anschlüssen erspart man sich das Löten am Streifen. Reserve einplanen: beim ersten Kleben geht oft einer verloren. |
| Kleber | Cyanacrylat für Messstreifen | HBK Z70 oder Micro-Measurements M-Bond 200; für erste Versuche dünnflüssiger Sekundenkleber | |
| Zubehör zum Kleben | Schleifpapier Körnung 320–400, Isopropanol oder Aceton, Teflonfolie zum Andrücken, Kaptonband als Abdeckung | | |
| Kabel | 2 Adern + Schirm, dünn und flexibel, je Kanal etwa 1 m | LiYCY 2 × 0,14 mm² | |
| Stecker für die Streifen, 2 Stück | JST PH, 3-polig, Raster 2,0 mm, mit angecrimpten Litzen | „JST PH 2.0 3-Pin Kabel" | Belegung an J3/J4: 1 = Speisung (EXC), 2 = Signal, 3 = Schirm |
| Piezofolie (Versuch), 2–3 Stück | PVDF-Folie mit Anschlüssen, Kapazität etwa 0,5–3 nF | TE Connectivity DT1-028K (dünn, ohne Schutzschicht) oder LDT1-028K (laminiert, mit Anschlussdrähten) | Bezeichnung und Ausführung vor dem Kauf im Datenblatt prüfen. Quer zur Laufachse neben den Messstreifen kleben. Höchstens 60 °C. |
| Stecker für die Folie | JST PH, 3-polig, wie für die Streifen | | Belegung an J5: 1 = Signal, 2 = frei, 3 = Masse (äußere Elektrode und Schirm) |
| Akku | LiPo 3,7 V, eine Zelle, **mit Schutzschaltung**, ab 800 mAh, Stecker JST PH 2-polig | 1000–1200 mAh | **Polung vor dem Anstecken gegen die Platine prüfen** (Beschriftung + und − an J2); die Stecker sind nicht einheitlich belegt. Beim ersten Anstecken darf kein USB-Kabel stecken: der Verpolschutz wirkt nur ohne USB. Für erste Versuche am Schreibtisch genügt USB ohne Akku. |
| USB-C-Kabel | Datenkabel, nicht nur Ladekabel | | |
| Bügelmessschraube | passend zum Laufdurchmesser, z. B. 25–50 mm | | Außendurchmesser an der Klebestelle für die Druckberechnung; ein Messschieber ist zu ungenau |
| Chronograph | | | Mündungsgeschwindigkeit für die Gegenprobe des Druckmaßstabs |

Die Messstreifen haben oft die längste Lieferzeit und sollten zuerst bestellt werden.

## 3. Verwendete Bauteile

Die Bestellnummern stehen in `gen/jlc_lite.py`, jede am 12.11.2026 (Piezo-Eingang: 15.11.2026) in der Teilesuche von JLCPCB mit Lagerbestand geprüft.
Abweichungen vom ursprünglichen Entwurf:

- **Brückenwiderstände 348 Ω statt 350 Ω.** 350 Ω mit 0,1 % ist bei JLCPCB nicht lieferbar. Folge ist ein fester
  Versatz von etwa −2,7 mV am Wandlereingang (Bereich ±37 mV), den die Firmware als Ruhepegel abzieht.
  Die Empfindlichkeit ändert sich nicht messbar.
- **Taster:** E-Switch TL3342F450QG, passend zur Lötfläche auf der Platine. Bestand bei JLCPCB am 15.11.2026: 259 Stück.
- **Akkustecker JST S2B-PH-SM4-TB:** Bestand am 15.11.2026: 134 Stück.
- **Wandler ADS131M04IPWR:** Bestand am 15.11.2026: 2483 Stück. Ist ein Bauteil vergriffen, bietet JLCPCB eine Vorbestellung an.
- **Piezo-Eingang (r2):** Verstärker TLV9061IDBVR (C398358), Rückkopplungskondensator 100 nF C0G 1206 (C170182).
