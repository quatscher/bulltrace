# Versetzte Kanäle: mehr Werte je Sekunde mit demselben Wandler

Versuch, Stand 16.12.2026. Die Idee kam aus einem Kommentar zur Veröffentlichung des Geräts: Der ADS131M04 hat vier
Kanäle und kann jeden um eine einstellbare Zeit versetzt abtasten lassen. Hängen mehrere Kanäle am selben
Messstreifen, füllt jeder die Lücken der anderen.

## Was es bringt und was nicht

| | Werte je Sekunde | Abstand | Bandbreite (−3 dB) |
|---|---|---|---|
| ein Kanal, 31,25 kSPS | 31 250 | 32 µs | 8,2 kHz |
| zwei Kanäle versetzt, je 31,25 kSPS | 62 500 | 16 µs | 8,2 kHz |
| ein Kanal, 62,5 kSPS | 62 500 | 16 µs | 16,4 kHz |
| zwei Kanäle versetzt, je 62,5 kSPS | 125 000 | 8 µs | 16,4 kHz |
| vier Kanäle versetzt, je 62,5 kSPS | 250 000 | 4 µs | 16,4 kHz |

- **Schneller wird das Gerät dadurch nicht.** Jeder Kanal hat dasselbe Filter wie vorher. Was es wegfiltert, bringt
  auch der vierte Kanal nicht zurück. Für mehr Bandbreite hilft nur die höhere Abtastrate.
- **Das Rauschen sinkt**, soweit es im Wandler entsteht: Jeder Kanal rauscht für sich, die Ausgleichskurve an der
  Spitze bekommt doppelt so viele Werte. Gerechnet mit einem Modellpuls von 350 µV und 12 µV unabhängigem Rauschen
  je Kanal (so viel wie am ersten Messtag) streut die Spitze eines Schusses bei 31,25 kSPS mit 1,3 % statt 1,8 %.
  Rauschen, das schon am Streifen oder im Kabel sitzt, sehen beide Kanäle gleich; dagegen hilft der Versatz nicht.
- **Nebenbei zeigt er, woher das Rauschen kommt:** Ist es in beiden Kanälen dasselbe, sitzt es vor dem Wandler.

## Am Gerät gemessen

Platine 1 ohne Messstreifen, Firmware `2026-12-16-versatz`. Der Wandler kann alle vier Kanäle auf ein internes
Prüfsignal schalten. `versatztest` erzeugt damit Sprünge und misst, wie weit sie in den Kanälen auseinanderliegen.

| | Soll | gemessen |
|---|---|---|
| zwei Kanäle, 15,6 kSPS | −32 µs | −31,9 bis −32,1 µs |
| zwei Kanäle, 31,25 kSPS | −16 µs | −15,9 bis −16,1 µs |
| zwei Kanäle, 62,5 kSPS | −8 µs | −7,9 bis −8,1 µs |
| vier Kanäle, 31,25 kSPS | −8 / −16 / +8 µs | auf 0,1 µs genau |
| vier Kanäle, 62,5 kSPS | −4 / −8 / +4 µs | auf 0,1 µs genau |

- Zwei Kanäle, je eine Minute am Stück: bei 31,25 kSPS 1,9 Millionen Rahmen, bei 62,5 kSPS 3,8 Millionen Rahmen, beide
  ohne Befund. Dazu 40 Probeaufnahmen bei 31,25 kSPS und 140 bei 62,5 kSPS, alle sauber.
- Die Aufnahmeschleife läuft dafür aus dem internen Speicher des ESP32 statt aus dem Flash. Aus dem Flash kam bei
  62,5 kSPS, je nach Lage des Codes, in bis zu 8 von 200 Aufnahmen eine Abtastung zu spät.
- Holt der ESP32 eine Abtastung zu spät ab (bei 62,5 kSPS ab etwa 16 µs, künstlich erzeugt), steht ein Wert von
  Kanal 2 an der falschen Stelle. Danach laufen die Kanäle von selbst wieder richtig. Der Wandler zeigt den Fall im
  Statuswort, die Firmware zählt ihn als fehlerhaften Rahmen und warnt an der Aufnahme.

**Noch nicht geprüft:** alles mit Messstreifen. Weder die Verdrahtung unten noch `versatztest cal` noch eine
versetzte Aufnahme mit echtem Signal sind am Gerät erprobt. Vier Kanäle sind nur mit dem Prüfsignal gemessen, nicht
im Dauerbetrieb und nicht als Aufnahme.

## Versuch auf der Platine r2: zwei Kanäle

Auf r2 sind die vier Eingänge fest vergeben: Streifen 1, Streifen 2, Brückenspannung, Piezofolie. Ohne neue Platine
gehen deshalb nur zwei Kanäle, und auch dafür müssen beide am selben Streifen hängen. Die Werte sind gerechnet
(Signal bei 400 µε und k = 2,1):

| | Umbau | Brückenspannung | Signal je Kanal | `cal 1` soll |
|---|---|---|---|---|
| A | R30 auslöten, J3 und J4 verbinden | 2,03 V | 425 µV (voll) | −868 ppm |
| B | nur J3 und J4 verbinden, zusätzlich 350 Ω (0,1 %) zwischen Pin 1 und 2 | 1,85 V | 194 µV (halb) | −434 ppm |
| C | nur J3 und J4 verbinden, zwei Streifen am Patronenlager | 1,85 V | 388 µV (voll) | −434 ppm |

„Verbinden" heißt: Pin 1 mit Pin 1 (EXC) und Pin 2 mit Pin 2 (SIG), am einfachsten im Kabel. **Beide Verbindungen
sind nötig.** Ohne den Umbau aus einer der drei Zeilen steht die Brücke am Anschlag, weil R20 und R30 dann parallel
liegen.

- **A ist der beste Versuch** mit einem Streifen. R30 ist der Widerstand von Kanal 2 zwischen SIG und Masse, Bauform
  0805. Die Platine ist danach nicht mehr für zwei getrennte Streifen zu gebrauchen, bis R30 wieder sitzt.
- B kostet die Hälfte des Signals und taugt nur zum Ausprobieren. Im Standprogramm dann den halben k-Faktor
  eintragen. `cal 1` meldet bei B und C eine Abweichung von −50 %, das ist so richtig.

Reihenfolge:

1. Am Schreibtisch, ohne Umbau: 350 Ω an J3 und 350 Ω an J4 (jeweils Pin 1–2), dann `versatztest cal`. Das misst den
   Versatz über die ganze Messkette samt Eingangsfiltern. Derselbe Aufbau beantwortet die offene Frage nach dem
   Rauschen von Kanal 1 (siehe [README.md](README.md)).
2. Umbau A, 350 Ω an das verbundene Kabel, `versatz 2`, `selftest`, `versatztest cal`.
3. Streifen anschließen und eine Probeaufnahme machen.

## Bedienung

- `versatz 2` schaltet ein, `versatz 1` aus. Nach einem Neustart ist der Versatz aus.
- `versatztest` misst den Versatz im Wandler (geht immer), `versatztest cal` mit dem Kalibriersprung über die ganze
  Messkette (braucht auf beiden Kanälen einen Streifen oder 350 Ω).
- Im Standprogramm: „Gerät prüfen und einstellen", Auswahl „Kanal 1 und 2".
- Die Aufnahme behält ihr Format. Die Kopfzeile nennt `versatz=2` und `versatz_us=-16.000`; die Spalte `kanal2_uV`
  gehört dann zu `t_us + versatz_us`. Gespeichert wird beides roh, zusammengesetzt wird erst bei der Auswertung.

Kanal 2 eilt vor und nicht nach: Der Wandler meldet neue Daten, wenn der späteste Kanal fertig ist. So liegt beim
Abholen immer ein vollständiges Paar bereit.

## Vier Kanäle: Vorgaben für eine nächste Platine

Nichts davon ist entschieden oder gezeichnet.

- **Alle vier Eingänge an dieselbe Brücke, so gleich wie möglich:** dieselben Filterbauteile, dieselbe Anordnung,
  dieselben Lagen, vom gemeinsamen Punkt an der Brücke sternförmig zum Wandler. Je Kanal P und N eng nebeneinander.
  So der Rat aus der Elektronik-Durchsicht, mit dem Zusatz, dass es nicht auf 100 % ankommt.
- Das passt zu den Zahlen. Ein Zentimeter Leitung macht weniger als 0,1 ns aus, gewollt sind 4 bis 8 µs. Die
  Eingangsfilter verzögern samt Brücke um rund 4 µs; 5 % Toleranz der Kondensatoren sind 0,2 µs. Die Verstärkungen
  weichen laut Datenblatt um typisch 0,1 % ab, gemessen mit dem Prüfsignal bis 0,3 %. Der Grund für gleiche Führung
  ist deshalb weniger die Laufzeit als die Einstreuung: Ein Kanal, der mehr Störung aufnimmt, bringt einen Zickzack in
  die Kurve.
- **Zu entscheiden:** Mit vier Kanälen am selben Streifen entfallen der zweite Streifen, die Piezofolie und die
  mitlaufende Messung der Brückenspannung. Die Brückenspannung lässt sich aus dem Kalibriersprung zurückrechnen. Eine
  Platine, die beides kann, braucht Lötbrücken oder 0-Ω-Widerstände an drei Eingängen.
- Firmware: Bei vier Kanälen wird 4 µs nach jeder Meldung schon der nächste Wert fertig. Wie spät der ESP32 dann
  abholen darf, muss neu gemessen werden.
