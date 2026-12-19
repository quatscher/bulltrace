# BullTrace Stand

Programm für den Schießstand: Gerät scharf schalten, die Kurve sofort sehen, Ladung und Geschwindigkeit dazu
eintragen, alles sichern. Es ist eine lokale Seite für Chrome oder Edge und braucht kein Internet und keine
Installation.

Stand 15.12.2026: am 28.11.2026 mit einem nachgebildeten Gerät, einem nachgebildeten bullistics und an Platine 1
über USB geprüft (Verbinden, Selbsttest, Aufnahmen bei 31,25 und 62,5 kSPS, Trennen, Wiederverbinden). Am ersten
Messtag (4.12.2026) lief es mit Platine 2 und einem Messstreifen an Kanal 1: 33 Aufnahmen in einer Sitzung über
gut anderthalb Stunden bei 31,25 kSPS, alle in der Sitzung gesichert, keine mit verlorenen oder verspäteten
Abtastungen.

Was die gesicherte Sitzung dieses Tages nicht enthält: Waffe, Ladung, Pulvermenge, Geschwindigkeit und Temperatur
waren nicht eingetragen (der Druck in bar ist erst nachträglich gerechnet worden), und keine Aufnahme trägt einen
Selbsttest oder Kalibriersprung; das Programm speichert beides mit, wenn es in derselben Verbindung ausgeführt
wurde. **Noch nicht geprüft: der Kalibriersprung mit angeschlossenem Messstreifen und das Eintragen von Ladung
und Geschwindigkeit während des Schießens.**

Was am 28.11.2026 herauskam:

- Die Platine startet neu, wenn die Steuerleitung DTR abfällt, solange RTS noch gesetzt ist. Das Programm nimmt
  deshalb nach dem Öffnen erst RTS, dann DTR weg; so bleiben Abtastrate und Schwellen beim Verbinden und Trennen
  erhalten. Das Öffnen der Schnittstelle selbst startet sie nicht neu.
- Bei 62,5 kSPS meldeten einzelne Aufnahmen verspätet abgeholte Abtastungen. Dahinter steckten zwei Dinge. Erstens
  lag die Grenze für „verspätet" (1,5 Abtastperioden = 24 µs) nur 1 bis 2 µs über dem üblichen Abstand, und
  „verloren" wurde aus zwei einzelnen Zeitstempeln gerundet. Zweitens verzögert Datenverkehr über USB während der
  Aufnahme das Abholen wirklich: in einem von 30 Versuchen fehlte dann eine Abtastung. Seit der Firmware
  2026-11-28.3 schweigt das Gerät während der Aufnahme, bestimmt Verluste aus je 32 Zeitstempeln am Anfang und
  Ende des Nachlaufs und warnt erst ab zwei Abtastperioden (`late2`). Danach an Platine 2: 100 Aufnahmen bei
  62,5 kSPS und 30 bei 31,25 kSPS ohne Verlust und ohne Warnung. Bei 31,25 kSPS trat in keinem Versuch etwas auf;
  das bleibt die Empfehlung für den Stand. `late` allein zeigt das Programm nur noch als Hinweis.

## Starten

Doppelklick auf `starten.bat`. Das öffnet `index.html` als eigenes Fenster in Chrome, sonst in Edge.
Firefox kann nicht mit dem Gerät sprechen.

Ohne Platine lässt sich alles mit „Ohne Gerät ausprobieren" üben. Die Kurven sind dann erfunden und in der
Schussliste als Übung markiert.

## Sprache

Die Oberfläche gibt es in Deutsch und Englisch. Umgeschaltet wird oben rechts mit **DE | EN**, auch mitten in einer
Sitzung; die Wahl merkt sich der Browser. Beim ersten Start gilt Deutsch, wenn der Browser Deutsch unter seinen
Sprachen führt, sonst Englisch. Mit der Sprache wechselt das Dezimaltrennzeichen der Anzeige (Komma oder Punkt);
eingeben lässt sich immer beides. Diese Beschreibung nennt die deutschen Texte.

Was sich mit der Sprache nicht ändert:

- **Einheiten:** m/s, mm, bar, °C und grain gelten in beiden Sprachen.
- **Dateien:** Dateinamen, Spaltennamen und feste Werte (`guete`: `sauber` oder `pruefen`) sind immer dieselben,
  damit eine Auswertung nicht von der Sprache abhängt. Nur die Spalte `hinweise` in `sitzung.csv` ist freier Text in
  der eingestellten Sprache.
- **Meldungen der Firmware:** Das Gerät sendet deutsch. Was das Programm davon deutet (scharf, Selbsttest,
  Kalibriersprung, abgelehnte Werte, die Warnung an einer Aufnahme), zeigt es mit eigenen Texten in der gewählten
  Sprache. Fehlermeldungen der Firmware und das Protokoll unter „Meldungen des Geräts" erscheinen im Wortlaut.
- **Der Name einer schon angelegten Sitzung** („… Schießstand").

Die Texte stehen in `i18n.js`, je Sprache eine Liste. Stand 15.12.2026: im Übungsbetrieb in Chrome geprüft
(umschalten, zurückschalten, neu laden), nicht mit einer Platine.

## Ablauf am Stand

1. Platine per USB anstecken, Schiebeschalter auf „EIN", **Gerät verbinden** (beim ersten Mal das Gerät in der
   Liste des Browsers auswählen; später verbindet sich die Seite von selbst).
2. **Ordner zum Speichern wählen.** Darin legt das Programm einen Unterordner für die Sitzung an und schreibt jeden
   Schuss sofort als Datei.
3. Unter „Sitzung" die **Waffe** wählen. Beim ersten Mal „Neue Waffe anlegen …" und die Maße eintragen (siehe
   „Waffe und Druckrechnung"); jede neue Sitzung bringt die zuletzt benutzte Waffe mit.
   Unter „Gerät prüfen und einstellen" den **Selbsttest** und den **Kalibriersprung** laufen lassen.
4. **Ladung für den nächsten Schuss** wählen („Neue Ladung anlegen …" beim ersten Mal) und die Pulvermenge
   eintragen. Beides gilt für alle folgenden Schüsse, bis du es änderst; bei einer Ladeleiter vor jedem Schuss nur
   die Menge. Die Temperatur steht unter „Sitzung".
5. Waffe in Anschlag, dann **Scharf schalten** (Klick oder Leertaste). Schießen.
6. Die Kurve erscheint, die Zeile darüber sagt, ob die Aufnahme sauber ist. v₀ vom Chronographen eintippen.
7. Weiter bei 5.

Der Taster „START" auf der Platine schaltet ebenfalls scharf; die Aufnahme landet genauso in der Liste.

## Was gespeichert wird

- **Im Browser:** jede Sitzung vollständig, auch ohne gewählten Ordner, und die Listen der Waffen und Ladungen.
  Alles ist nach einem Neustart der Seite wieder da („Frühere Sitzung öffnen"), aber nur in diesem Browser auf
  diesem Rechner.
- **Im Ordner** (wenn gewählt), je Sitzung ein Unterordner `JJJJ-MM-TT_hhmm`:
  - `schuss_001.csv` usw.: die Zeilen des Geräts unverändert, dazu als zweite Zeile `# stand {…}` mit Schussnummer,
    Uhrzeit, v₀, Notiz und Temperatur, dazu `ladung` und `pulver_gr` (Ladung und Pulvermenge dieses Schusses),
    `waffe` (alle Maße und Einstellungen der Auswertung), `geraet` (Auslöseschwellen, Kennung der Platine, Stand
    der Firmware) und `pruefung` (letzter Selbsttest und Kalibriersprung vor dem Schuss). Die Kopfzeile des Geräts
    nennt Platine und Firmware ebenfalls (`id=`, `fw=`), sobald die Firmware vom 28.11.2026 aufgespielt ist.
    Ab der Firmware vom 19.12.2026 steht dort auch `wortbreite=`: Bei 62,5 kSPS sendet der Wandler 16-Bit-Worte, die
    Werte von Kanal 1 und 2 liegen dann in Stufen von 1,14 µV.
    Zeilen mit `#` sind Kommentare.
    Spalten: `t_us,kanal1_uV,kanal2_uV,bruecke_V,piezo_mV` (Rohwerte, Ruhepegel nicht abgezogen).
  - `sitzung.csv`: eine Zeile je Schuss mit den Kennwerten.
- **„Sitzung als Datei sichern":** eine einzelne JSON-Datei mit allem, zum Mitnehmen auf einen anderen Rechner
  („Dateien laden" liest sie wieder ein, ebenso einzelne Aufnahmen von `bt.py -o`).

## Was angezeigt wird

- Brückensignal von Kanal 1 mit abgezogenem Ruhepegel, Dehnung nach oben. Umschaltbar auf µε und, wenn die
  Laufmaße eingetragen sind, auf bar. Gezeichnet ist jede Abtastung, ungeglättet.
- Spitze, Anstiegszeit 10–90 %, Breite bei halber Höhe, Rauschen im Vorlauf.
- An der Spitze dunkel die Ausgleichskurve, aus der die Spitze gelesen ist, mit einem Ring an ihrem höchsten Punkt.
- Kanal 2 und Piezofolie, sobald dort etwas angeschlossen ist.
- Frühere Schüsse der Sitzung blass im Hintergrund.

## Wie die Spitze gelesen wird

Seit dem 15.12.2026 liest das Programm die Kennwerte so:

1. **Ruhepegel:** der Median aller Abtastungen bis 1 ms vor der Auslösung. Das Rauschen ist ihre Streuung, die
   Brückenspannung ihr Mittel im selben Abschnitt.
2. **Stelle der Spitze:** der höchste Punkt des über 160 µs geglätteten Signals (gleitendes Mittel über 3, 5 oder
   11 Abtastungen bei 15,6, 31,25 oder 62,5 kSPS) zwischen 0,1 ms vor und 0,8 ms nach der Auslösung.
3. **Höhe der Spitze:** Durch die ungeglätteten Abtastungen bis 192 µs vor und nach dieser Stelle (7, 13 oder 25
   Werte) wird ein Polynom 4. Grades gelegt (kleinste Quadrate). Sein größter Wert im Umkreis von 100 µs ist die
   Spitze. Reichen die Abtastungen dafür nicht, etwa weil die Aufnahme vorher endet, gibt es keine Spitze; das
   Programm setzt keinen Ersatzwert ein.
4. **Anstieg und Breite** gelten für die geglättete Kurve und deren eigene Höhe: die Zeit zwischen 10 % und 90 %
   im Anstieg und die Zeit zwischen den beiden Stellen halber Höhe, jeweils geradlinig zwischen zwei Abtastungen.

Warum nicht einfacher: Das Glätten flacht die Kuppe ab. Am ersten Messtag (.223 Rem., 24 Schüsse) lag der höchste
Punkt der geglätteten Kurve im Mittel 3 % unter der Spitze nach dieser Lesung, bei den schmaleren Kurven mehr. Der
höchste Einzelwert liegt dagegen zu hoch, weil unter den Abtastungen nahe der Spitze immer eine vom Rauschen nach
oben getragen ist, an diesem Tag im Mittel um rund 70 bar oder 2 %. Bis zum 15.12.2026 zeigte das Programm diesen
höchsten Einzelwert und nahm als Ruhepegel das Mittel bis 2 ms vor der Auslösung; Zahlen aus älteren Tabellen
(`sitzung.csv`) sind deshalb etwas höher. Die Rohwerte in den Dateien sind davon nicht berührt, und eine geladene
Sitzung wird beim Öffnen nach der neuen Lesung gerechnet.

Geprüft ist die Lesung an gerechneten Kurven ohne Rauschen, die bei .223 Rem. zu erwarten sind (sie liest dort bei
allen drei Abtastraten etwa 0,3 % zu tief, das Glätten allein 3 bis 4 %) und mit dem Rauschen des Messtags bei
31,25 kSPS: Die Lesung eines einzelnen Schusses streut dann um rund 90 bar. Für die beiden anderen Abtastraten gibt
es noch keine Messung mit Rauschen. `test/test_core.js` enthält eine gerechnete Aufnahme je Abtastrate, deren
Sollwerte aus einer zweiten, unabhängigen Umsetzung derselben Vorschrift stammen.

Kanal 1 wird im genannten Fenster gelesen, weil die Auslösung von diesem Kanal kommt. Liegt die höchste Stelle der
Aufnahme außerhalb, sagt das Programm das in der Zeile über der Kurve. Kanal 2 erreicht seine Spitze später; dort
gilt die ganze Aufnahme.

### Versetzte Kanäle

Sind Kanal 1 und 2 am selben Streifen angeschlossen und versetzt abgetastet (Kopfzeile `versatz=2`, siehe
`lite/VERSETZTE-KANAELE.md`), setzt das Programm beide zu einer Kurve mit doppelter Abtastrate zusammen und liest sie
nach derselben Vorschrift wie oben. Jeder Kanal behält dafür seinen eigenen Ruhepegel; ohne das läge die Kurve im
Zickzack. Einen eigenen Kanal 2 gibt es dann nicht. Die Dateien enthalten weiter die Rohwerte beider Kanäle.

Bei jedem Schuss vergleicht das Programm die beiden Kanäle und meldet, wenn Kanal 2 um mehr als eine halbe
Abtastperiode neben dem eingestellten Versatz liegt oder sein Signal um mehr als 5 % abweicht, jeweils nur, wenn das
deutlich über dem Rauschen liegt. Ist Kanal 2 nicht angeschlossen oder rauscht er vor dem Schuss mehr als doppelt so
stark wie Kanal 1, wird nur Kanal 1 ausgewertet, mit einem Hinweis.
Geprüft ist das mit gerechneten Aufnahmen, noch nicht mit einem Streifen.

## Ladung

Eine Ladung hat Bezeichnung, Pulver, Geschoss, Geschossgewicht (gr), Patronenlänge (mm) und Hülse; alles ist
freiwillig, eine Bezeichnung allein („Fabrikpatrone …") genügt. Die Pulvermenge (gr) gehört nicht zur Ladung,
sondern zum Schuss, damit eine Ladeleiter mit einer Ladung auskommt.

- Ladung und Menge im Formular gelten für den **nächsten** Schuss. Ein schon aufgenommener Schuss ändert sich dadurch
  nicht; vergisst man vor dem Schuss umzustellen, trägt „Diese Ladung auch für Schuss N eintragen" es nach.
- Jeder Schuss hält eine eigene Kopie seiner Ladung. Wird eine Ladung in ihren Feldern berichtigt, gilt das für
  alle Schüsse der offenen Sitzung mit dieser Ladung. Löschen entfernt sie nur aus der Liste.
- Die Schussliste zeigt kurz Menge und Pulver, die volle Angabe steht im Hinweistext der Zeile und im Kopf.
- Ladungen aus bullistics zu holen ist noch nicht gebaut.

## Waffe und Druckrechnung

Eine Waffe trägt alles, was die Umrechnung in bar braucht. Sie wird einmal angelegt („Waffe und Auswertung") und
gilt dann für jede neue Sitzung, bis eine andere gewählt wird. Die Sitzung hält eine eigene Kopie der Maße; öffnet
man eine Sitzung, deren Waffe nicht (mehr) in der Liste steht, kommt sie wieder in die Liste.

| Feld | Wozu |
|---|---|
| Name, Patrone, Lauflänge | Zuordnung; für den späteren Vergleich mit der Rechnung |
| Geschossdurchmesser | Schätzung des Längszugs (siehe unten); später die Fläche für die Skalierung über v₀ |
| Außendurchmesser des Laufs, Innendurchmesser des Patronenlagers an der Messstelle von Kanal 1 | Pflicht für den Druck in bar |
| Wandstärke der Hülse an der Messstelle | Anteil des Drucks, den die Hülse trägt; ohne Angabe fehlt er |
| Abstand der Messstellen vom Stoßboden, Außendurchmesser bei Kanal 2 | werden nur mitgespeichert (zeitlicher Vergleich mit der Rechnung) |
| k-Faktor (2,1), Elastizitätsmodul (205000 N/mm²), Querkontraktionszahl (0,29), Streckgrenze der Hülse (350 N/mm²) | Vorgaben in Klammern |
| Längszug-Anteil | leer = geschätzt, sonst 0 bis 1 |

Die Rechnung:

1. Dehnung ε = 4 · Brückensignal / (k · Brückenspannung).
2. Druck auf die Lagerwand, dickwandiges Rohr: p = ε · E · (ra² − ri²) / (ri² · (2 − ν · f)).
   f ist der Anteil des Längszugs eines beidseitig verschlossenen Rohrs, den die Laufwand an der Messstelle trägt.
   Längszug macht den Lauf dünner, der Streifen misst dann weniger. Mit f = 0 wäre der Druck bis 17 % zu niedrig.
   Geschätzt wird f = 1 − (Geschossdurchmesser / Lagerdurchmesser)², das ist die Ringfläche an der Schulter des
   Lagers, auf die der Gasdruck den Lauf nach vorn schiebt. Ohne Geschossdurchmesser gilt 0,5.
3. Gasdruck = Druck auf die Lagerwand + Anteil der Hülse. Das gestreckte Messing trägt
   Streckgrenze · Wandstärke / mittlerer Radius, bei 0,5 mm Wand rund 300 bar. Zugeschlagen wird das nur im
   zusammenhängenden Bereich um die Spitze, in dem Kanal 1 klar über dem Rauschen steht; die Kurve hat deshalb am
   Fuß und am Ende eine Stufe. Darunter liegt die Hülse noch nicht an, und der Streifen sieht den Druck nicht.

Die Schritte 2 und 3 sind eigene Abschätzungen, nicht gegen Literatur oder ein anderes Programm geprüft. Nicht
erfasst sind die Massenträgheit des Laufs und die Reibung von Hülse und Geschoss (beides erhöht f etwas) sowie das
Spiel der Hülse im Lager. Faktoren (k, Maße, Längszug) fängt die spätere Skalierung über die Geschwindigkeit auf,
den Anteil der Hülse nicht.

**Stand 15.12.2026:** Nach dem ersten Messtag (.223 Rem.) wurden die Zahlen in bar an gedruckten Ladedaten mit
Druckangabe geprüft: Die Linie dieser Daten liegt im Mittel 4 % über den Messwerten; der wahre Druck kann knapp ein
Zehntel unter der Anzeige oder bis zu einem Fünftel darüber liegen. Dasselbe steht im Hinweistext des Programms
unter „Waffe und Auswertung". Bis zum 15.12.2026 standen hier 8 % und „bis zu einem Viertel darüber": Die Zahlen
galten für die Spitze der geglätteten Kurve, die zu niedrig liegt (siehe „Wie die Spitze gelesen wird"). Die noch
frühere Angabe von 5 bis 10 % Unsicherheit ist ersetzt. Siehe „Grenzen" in der [README](../README.de.md#grenzen).

## Waffen aus bullistics

Optional kann das Standprogramm die eigenen Waffen aus einem Bullistics-Konto laden (experimentell, noch nicht
freigeschaltet; bisher nur gegen einen Nachbau geprüft, `test/mock_bullistics.py`). Von der Festplatte geöffnet
(`starten.bat`) bleibt es bei der Eingabe von Hand.

## Aufbau

| Datei | Inhalt |
|---|---|
| `index.html`, `style.css` | Oberfläche |
| `app.js` | Verbindung (Web Serial), Schussliste, Diagramm, Speichern |
| `i18n.js` | alle Texte des Programms in Deutsch und Englisch, Dezimaltrennzeichen, Wahl der Sprache beim Start |
| `core.js` | Ausgaben des Geräts lesen, Aufnahme auswerten, Selbsttest und Kalibriersprung beurteilen, Dateien erzeugen, nachgebildetes Gerät; hier stehen auch die Abtastraten und Grenzwerte des Geräts |
| `vendor/chart.umd.min.js` | Chart.js 4.6.1 (MIT-Lizenz, siehe `vendor/LICENSE-chartjs.md`) |
| `vendor/fonts/`, `vendor/paper-grain.svg` | Schriften (Bricolage Grotesque, DM Sans, JetBrains Mono; OFL-1.1, Lizenztexte liegen bei) und Papierstruktur des Diagramms |
| `remote.js` | Abruf der Waffen aus einem Bullistics-Konto (experimentell) |
| `sw.js` | Offline-Kopie der Seite, wenn sie von einem Server kommt; die Dateiliste darin muss zu `index.html` und `style.css` passen (der Test prüft das) |
| `test/test_core.js` | Tests für `core.js`, die beiden Sprachfassungen in `i18n.js` (gleiche Einträge, jeder benutzt, `index.html` passt zur deutschen) und die Dateiliste in `sw.js`: `node stand/test/test_core.js` |
| `test/mock_bullistics.py` | nachgebildetes bullistics zum Ausprobieren: `python stand/test/mock_bullistics.py`, dann `http://localhost:8377/stand/index.html` |
| `test/aufnahme_platine1_31k.csv` | echte Aufnahme der ersten Platine vom 27.11.2026 (ohne Messstreifen) |

Farben und Schriften sind im Stil von Bullistics gehalten; die Werte stehen in `style.css`. Die Schaltflächen sind
eckig und haben eine Kante, damit am Stand sofort klar ist, was sich anklicken lässt. Die Messkurve ist grün; Orange
bleibt dem Akzent und der später überlagerten Rechenkurve vorbehalten.

Die Skripte sind bewusst gewöhnliche Dateien ohne Module und ohne Bauschritt: So lässt sich die Seite direkt von der
Festplatte öffnen. `core.js` braucht außer `i18n.js` (für seine Texte) nichts, hat keine Abhängigkeit zur Oberfläche.
