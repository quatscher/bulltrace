// BullTrace Stand – Kern: Ausgaben des Geraets lesen, Aufnahmen auswerten, Dateien erzeugen.
// Ohne Oberflaeche; laeuft im Browser (window.BT) und fuer die Tests in Node (module.exports).
// Texte fuer den Nutzer (Hinweise, Urteile) kommen in der eingestellten Sprache aus i18n.js.
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(require('./i18n.js'));
  else root.BT = factory(root.BTLang);
})(typeof self !== 'undefined' ? self : this, function (L) {
  'use strict';
  var t = L.t, tn = L.tn;

  var CAPTURE_START = '# bulltrace_lite';
  var CAPTURE_END = '# ende';
  var STAND_LINE = '# stand ';          // Angaben des Standprogramms zum Schuss, zweite Zeile einer gespeicherten Aufnahme
  var COLUMNS = ['t_us', 'k1_uV', 'k2_uV', 'exc_V', 'pz_mV'];     // Spalten einer Aufnahme
  var FULL_SCALE_UV = 37500;            // Messbereich der Brueckenkanaele bei Verstaerkung 32
  var THR_UV = [5, 30000];              // erlaubte Ausloeseschwelle der Brueckenkanaele (Befehl "thr")
  // Vorgaben der Auswertung: k-Faktor des Messstreifens; Elastizitaetsmodul (N/mm²) und Querkontraktionszahl von
  // Laufstahl; Streckgrenze des Huelsenmessings am Huelsenkoerper in N/mm² (Richtwert, je nach Haerte 300 bis 400)
  var DEFAULTS = { k: 2.1, E: 205000, nu: 0.29, case_yield: 350 };
  // Brueckenspannung mit angeschlossenem Messstreifen (etwa 1,85 V); ohne Streifen sind es etwa 2,24 V
  var EXC_MIN_V = 1.6, EXC_MAX_V = 2.1;
  // Lesung der Spitze, in Mikrosekunden (siehe "Wie die Spitze gelesen wird" in README.md):
  var BASE_END_US = -1000;                      // Ruhepegel, Rauschen, Brueckenspannung: alles vor 1 ms vor der Ausloesung
  var SMOOTH_US = 160;                          // gleitendes Mittel: Stelle der Spitze, Anstieg und Breite
  var PEAK_FROM_US = -100, PEAK_TO_US = 800;    // dort wird die Spitze von Kanal 1 gesucht
  var FIT_US = 200, FIT_DEGREE = 4;             // Polynom durch die Werte bis 200 µs neben der Stelle der Spitze
  var FIT_SEARCH_US = 100;                      // sein hoechster Punkt wird bis 100 µs neben ihr gesucht
  // Abtastraten des Geraets: Befehl "rate <arg>", Ueberabtastung, erwartetes Rauschen der Brueckenkanaele
  // und des Piezokanals (Verstaerkung 1) laut Datenblatt
  var RATES = [
    { arg: 15, osr: 256, sps: 15625, noise_uV: 2.4, pzNoise_uV: 11 },
    { arg: 31, osr: 128, sps: 31250, noise_uV: 3.4, pzNoise_uV: 21 },
    { arg: 62, osr: 64, sps: 62500, noise_uV: 5.6, pzNoise_uV: 75 }
  ];
  // die Abtastrate des Geraets, die einer gemessenen am naechsten liegt
  function rateFor(sps) {
    return RATES.reduce(function (best, r) { return Math.abs(r.sps - sps) < Math.abs(best.sps - sps) ? r : best; });
  }
  // ein Brueckenkanal ohne Messstreifen steht am Rand des Messbereichs
  function atRail(uV) { return Math.abs(uV) >= FULL_SCALE_UV - 100; }

  // "a=1 b=2.5 c=text" -> {a: 1, b: 2.5, c: 'text'}; Woerter ohne "=" werden uebergangen
  function parseKeyValues(text) {
    var out = {};
    text.split(/\s+/).forEach(function (tok) {
      var i = tok.indexOf('=');
      if (i <= 0) return;
      var key = tok.slice(0, i), val = tok.slice(i + 1);
      var num = Number(val);
      out[key] = val !== '' && isFinite(num) ? num : val;
    });
    return out;
  }

  // Zerlegt einen Zeichenstrom in Zeilen (das Geraet sendet \r\n)
  function LineSplitter(onLine) {
    var rest = '';
    this.push = function (chunk) {
      rest += chunk;
      var parts = rest.split('\n');
      rest = parts.pop();
      for (var i = 0; i < parts.length; i++) onLine(parts[i].replace(/\r$/, ''));
    };
    this.reset = function () { rest = ''; };
  }

  // Deutet die Zeilen des Geraets. handlers: line, status, armed, captureStart, captureProgress, capture,
  // selftest, cal, ready, notice (alle optional)
  function DeviceParser(handlers) {
    var h = handlers || {};
    var cap = null, cols = null;   // laufende Aufnahme und ihre Spalten
    var st = null;                 // laufender Selbsttest
    function emit(name, a, b) { if (h[name]) h[name](a, b); }

    function finishCapture() {
      var c = cap;
      COLUMNS.forEach(function (name, i) { c[name] = Float64Array.from(cols[i]); });
      cap = cols = null;
      emit('armed', false, 'aufnahme');
      emit('capture', c);
    }
    function finishSelftest() {
      var done = st;
      st = null;
      emit('selftest', done);
    }

    this.capturing = function () { return !!cap; };
    // neue Verbindung: was von der vorigen halb empfangen ist, verwerfen
    this.reset = function () { cap = cols = st = null; };

    this.feed = function (line) {
      emit('line', line);
      if (cap) {
        // die Angaben des Standprogramms gehoeren nicht zu den Zeilen des Geraets (raw)
        if (line.indexOf(STAND_LINE) === 0) {
          try { cap.meta = JSON.parse(line.slice(STAND_LINE.length)); } catch (e) { /* fremde Zeile */ }
          return;
        }
        cap.raw.push(line);
        if (line.indexOf(CAPTURE_END) === 0) { finishCapture(); return; }
        if (line.charAt(0) === '#') {
          if (line.indexOf('# WARNUNG') === 0) cap.warning = line.slice(2);
          return;
        }
        var p = line.split(',');
        if (p.length >= COLUMNS.length && isFinite(Number(p[0]))) {
          for (var i = 0; i < COLUMNS.length; i++) cols[i].push(Number(p[i]));
          if (cols[0].length % 500 === 0) emit('captureProgress', cols[0].length);
        }
        return;
      }
      if (line.indexOf(CAPTURE_START) === 0) {
        cap = { header: parseKeyValues(line), warning: null, meta: null, raw: [line] };
        cols = COLUMNS.map(function () { return []; });
        st = null;
        emit('captureStart', cap.header);
        return;
      }
      var text = line.trim();
      if (!text) return;
      if (st) {
        var part = /^(uebertragung|kanal1|kanal2|zeittest) |^(piezo) ruhe_mV/.exec(text);
        if (part) { st[part[1] || part[2]] = parseKeyValues(text); return; }
        if (text.indexOf('erwartet:') === 0) return;
        // "piezo: ..." ist die letzte Zeile; eine unerwartete Zeile schliesst den Selbsttest ebenfalls ab
        // und wird danach normal gedeutet
        finishSelftest();
        if (text.indexOf('piezo:') === 0) return;
      }
      if (text.indexOf('selftest ') === 0) { st = parseKeyValues(text); return; }
      if (text.indexOf('rate_sps=') === 0) { emit('status', parseKeyValues(text)); return; }
      if (text.indexOf('cal kanal=') === 0) { emit('cal', parseKeyValues(text)); return; }
      if (text === 'scharf' || text === 'scharf (Taster)') { emit('armed', true, text === 'scharf' ? 'befehl' : 'taster'); return; }
      if (text === 'entschaerft') { emit('armed', false, 'befehl'); return; }
      if (text.indexOf('# BullTrace Lite bereit') === 0) { emit('ready'); return; }
      // Meldungen der Firmware sind deutsch und werden im Wortlaut gezeigt
      if (text.indexOf('FEHLER') >= 0) { emit('notice', { level: 'error', text: t('dev.reports', { text: text.replace(/^#\s*/, '') }) }); return; }
      if (text.indexOf('# ADC-Kennung') === 0) { emit('notice', { level: 'info', text: t('dev.reports', { text: text.slice(2) }) }); return; }
      // das Geraet lehnt einen Wert ab und nennt, was erlaubt ist; der alte Wert gilt dann weiter
      if (text.indexOf('thr <uV>:') === 0) {
        emit('notice', { level: 'error', text: t('dev.thrRange', { min: THR_UV[0], max: THR_UV[1] }) });
        return;
      }
      if (text.indexOf('pzthr <mV>:') === 0) {
        // "pzthr <mV>: 0 (aus) bis 1000 bei dieser Verstaerkung": die obere Grenze haengt von der Verstaerkung ab
        var top = /bis (\S+)/.exec(text);
        emit('notice', { level: 'error', text: t('dev.pzthrRange', { max: top ? top[1] : '?' }) });
        return;
      }
      if (/^(rate 15, 31 oder 62|versatz 1 oder 2|pzgain 1, 2, 4|cal 1 oder cal 2)/.test(text)) {
        emit('notice', { level: 'error', text: t('dev.rejected', { text: text.replace(' oder ', ' ' + t('dev.or') + ' ') }) });
        return;
      }
      if (text.indexOf('nicht moeglich, solange scharf') === 0) { emit('notice', { level: 'warn', text: t('dev.busyArmed') }); return; }
    };
  }

  // Text einer gespeicherten Aufnahme (Datei des Standprogramms oder von bt.py -o) -> Aufnahme oder null
  function parseCaptureText(text) {
    var result = null;
    var parser = new DeviceParser({ capture: function (c) { if (!result) result = c; } });
    new LineSplitter(function (l) { parser.feed(l); }).push(text + '\n');
    return result;
  }

  function mean(a, from, to) {
    var s = 0;
    for (var i = from; i < to; i++) s += a[i];
    return to > from ? s / (to - from) : 0;
  }
  function rms(a, from, to, m) {
    var s = 0;
    for (var i = from; i < to; i++) s += (a[i] - m) * (a[i] - m);
    return to > from ? Math.sqrt(s / (to - from)) : 0;
  }
  function median(a, from, to) {
    var s = Float64Array.from(Array.prototype.slice.call(a, from, to)).sort(), m = s.length >> 1;
    return !s.length ? 0 : s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
  }
  // Zeitpunkt, an dem y zuletzt vor der Stelle i steigend den Wert level kreuzt, linear zwischen zwei Abtastungen;
  // null, wenn y davor nie unter level liegt
  function crossUp(t, y, level, i) {
    var j = i;
    while (j > 0 && y[j] >= level) j--;
    if (y[j] >= level || j + 1 >= y.length) return null;
    return t[j] + (level - y[j]) / (y[j + 1] - y[j]) * (t[j + 1] - t[j]);
  }
  // Zeitpunkt, an dem y zuerst nach der Stelle i fallend den Wert level kreuzt; null, wenn y danach nie darunter liegt
  function crossDown(t, y, level, i) {
    var j = i, last = y.length - 1;
    while (j < last && y[j + 1] >= level) j++;
    if (j >= last) return null;
    return t[j] + (y[j] - level) / (y[j] - y[j + 1]) * (t[j + 1] - t[j]);
  }
  // Gleitendes Mittel ueber SMOOTH_US, um jede Stelle zentriert und an den Enden der Aufnahme gekappt. Die Breite
  // ist SMOOTH_US mal Abtastrate, gerundet; gemittelt wird ueber die halbe Breite (abgerundet) nach beiden Seiten:
  // 3, 5 und 11 Abtastungen bei 15,6, 31,25 und 62,5 kSPS
  function smoothHalf(rate) { return Math.max(1, Math.round(SMOOTH_US * 1e-6 * rate)) >> 1; }
  function smooth(y, rate) {
    var h = smoothHalf(rate), n = y.length, out = new Float64Array(n);
    for (var i = 0; i < n; i++) out[i] = mean(y, Math.max(0, i - h), Math.min(n - 1, i + h) + 1);
    return out;
  }
  // Hoehe der Spitze an der Stelle i0: Polynom 4. Grades durch die ungeglaetteten Werte von i0 − n bis i0 + n
  // (n = Abtastungen in 200 µs, abgerundet: 3, 6 und 12), kleinste Quadrate ueber x = Abstand / 200 µs; die Spitze
  // ist sein groesster Wert im 1-µs-Raster bis 100 µs neben i0. Liefert {value, offset_us, coef, span_us} (Hoehe,
  // ihre Lage gegen i0, das Polynom ueber x, halbe Breite der benutzten Werte) oder null, wenn die Werte dafuer
  // nicht in der Aufnahme liegen: dann gibt es keine Lesung, auch keine ersatzweise.
  function fitPeak(v, rate, i0) {
    var q = FIT_US * rate / 1e6, n = Math.floor(q), m = FIT_DEGREE + 1, r, c, k;
    if (!(n >= 1) || 2 * n + 1 < m || i0 - n < 0 || i0 + n >= v.length) return null;
    var s = [], b = [], a = [], coef = [];
    for (k = 0; k <= 2 * FIT_DEGREE; k++) s.push(0);
    for (k = 0; k < m; k++) b.push(0);
    for (var j = -n; j <= n; j++) {
      var x = j / q, p = 1;
      for (k = 0; k <= 2 * FIT_DEGREE; k++) {
        s[k] += p;
        if (k < m) b[k] += p * v[i0 + j];
        p *= x;
      }
    }
    // Normalgleichungen (5 × 5), Gauss mit Spaltenpivot
    for (r = 0; r < m; r++) {
      a.push([]);
      for (c = 0; c < m; c++) a[r].push(s[r + c]);
      a[r].push(b[r]);
    }
    for (c = 0; c < m; c++) {
      var piv = c;
      for (r = c + 1; r < m; r++) if (Math.abs(a[r][c]) > Math.abs(a[piv][c])) piv = r;
      var row = a[c]; a[c] = a[piv]; a[piv] = row;
      for (r = c + 1; r < m; r++) {
        var f = a[r][c] / a[c][c];
        for (k = c; k <= m; k++) a[r][k] -= f * a[c][k];
      }
    }
    for (r = m - 1; r >= 0; r--) {
      var rest = 0;
      for (c = r + 1; c < m; c++) rest += a[r][c] * coef[c];
      coef[r] = (a[r][m] - rest) / a[r][r];       // coef[k] gehoert zu x hoch k
    }
    var best = -Infinity, at = 0;
    for (k = -FIT_SEARCH_US; k <= FIT_SEARCH_US; k++) {
      var y = polyAt(coef, k / FIT_US);
      if (y > best) { best = y; at = k; }
    }
    return isFinite(best) ? { value: best, offset_us: at, coef: coef, span_us: n / q * FIT_US } : null;
  }
  function polyAt(coef, x) {
    var y = 0;
    for (var c = coef.length - 1; c >= 0; c--) y = y * x + coef[c];
    return y;
  }

  // Dehnung in µε aus dem Brueckensignal einer Viertelbruecke: ε = 4 · ΔU / (k · U_Speisung)
  function strainFromSignal(signal_uV, exc_V, k) {
    return exc_V > 0 && k > 0 ? 4 * signal_uV / (k * exc_V) : NaN;
  }
  // Innendruck in bar aus der Umfangsdehnung aussen an einem dickwandigen Rohr (Lamé):
  // ε = p · ri² · (2 − ν · f) / (E · (ra² − ri²));  E in N/mm², Durchmesser in mm.
  // f (axial) ist der Anteil des Laengszugs eines beidseitig verschlossenen Rohrs, den die Wand an der Messstelle
  // traegt. Laengszug macht das Rohr duenner (Querkontraktion ν), der Streifen misst dann weniger Dehnung.
  // Ohne ν und f gilt die Formel fuer ein Rohr ohne Laengszug.
  function pressureFromStrain(strain_ue, E_Nmm2, outer_mm, inner_mm, nu, axial) {
    if (!(outer_mm > inner_mm) || !(inner_mm > 0) || !(E_Nmm2 > 0)) return NaN;
    var ra2 = outer_mm * outer_mm / 4, ri2 = inner_mm * inner_mm / 4;
    var c = 2 - (nu > 0 && axial > 0 ? nu * axial : 0);
    return strain_ue * 1e-6 * E_Nmm2 * (ra2 - ri2) / (c * ri2) * 10;
  }
  // Anteil des Laengszugs (0 bis 1): der eingetragene Wert, sonst aus Geschoss- und Lagerdurchmesser geschaetzt.
  // Der Gasdruck schiebt den Lauf an der Schulter des Lagers nach vorn (Ringflaeche zwischen Lager und Bohrung);
  // diese Kraft laeuft als Zug durch die Wand an der Messstelle. Massentraegheit des Laufs und Reibung von Huelse
  // und Geschoss sind dabei nicht erfasst. Ohne Geschossdurchmesser gilt 0,5 (Flaschenhals-Buechsenpatrone).
  function axialShare(s) {
    if (typeof s.axial === 'number' && isFinite(s.axial)) return Math.min(1, Math.max(0, s.axial));
    if (s.bore_mm > 0 && s.inner_mm >= s.bore_mm) return 1 - (s.bore_mm * s.bore_mm) / (s.inner_mm * s.inner_mm);
    return 0.5;
  }
  // Was die Huelse selbst traegt, in bar. Das Messing liegt an der Lagerwand an und ist bei Gebrauchsdruck
  // gestreckt; ein duennes Rohr mit Wandstaerke t und mittlerem Radius r haelt dann Streckgrenze · t / r.
  // Dieser Teil des Gasdrucks kommt am Lauf nicht an.
  function caseShare(s) {
    var t = s.case_wall_mm, r = s.inner_mm / 2 - t / 2;
    if (!(t > 0) || !(r > 0)) return 0;
    return (s.case_yield > 0 ? s.case_yield : DEFAULTS.case_yield) * t / r * 10;
  }

  // Kennwerte eines Kanals aus dem Vorlauf (die Abtastungen vor baseEnd): Ruhepegel (Median) und Rauschen
  // (Streuung), dazu das Signal ab Ruhepegel mit seinem hoechsten und tiefsten Einzelwert.
  // sign = -1 fuer die Brueckenkanaele (Dehnung ergibt negative Spannung), +1 fuer den Piezokanal.
  function channelStats(raw, sign, baseEnd) {
    var n = raw.length, base = median(raw, 0, baseEnd);
    var sig = new Float64Array(n), iMax = 0, iMin = 0;
    for (var i = 0; i < n; i++) {
      sig[i] = sign * (raw[i] - base);
      if (sig[i] > sig[iMax]) iMax = i;
      if (sig[i] < sig[iMin]) iMin = i;
    }
    return { baseline: base, noise: rms(raw, 0, baseEnd, mean(raw, 0, baseEnd)), signal: sig, max: sig[iMax], min: sig[iMin] };
  }
  // Lesung eines Brueckenkanals, ergaenzt st. Die Stelle der Spitze (iPeak) ist der hoechste Punkt des ueber
  // 160 µs geglaetteten Signals zwischen den Abtastungen from und to. Die Hoehe (peak) liest fitPeak dort aus den
  // ungeglaetteten Werten: das Mittel flacht die Kuppe ab (bei .223 Rem. um rund 3 %), der hoechste Einzelwert
  // liegt durch das Rauschen zu hoch. Anstieg 10-90 % und Breite bei halber Hoehe gelten fuer die geglaettete
  // Kurve und ihre eigene Hoehe. Ohne Lesung ist peak NaN und clear false.
  function readPeak(st, t_ms, rate, from, to) {
    var g = smooth(st.signal, rate), i0 = from;
    for (var i = from + 1; i <= to; i++) if (g[i] > g[i0]) i0 = i;
    var fit = from >= 0 && to >= from ? fitPeak(st.signal, rate, i0) : null;
    st.smooth = g;
    st.iPeak = Math.max(0, i0);
    st.tPeak_ms = t_ms[st.iPeak];
    st.fit = fit;
    st.peak = fit ? fit.value : NaN;
    st.rise_ms = st.width_ms = null;
    st.clear = st.peak > 5 * st.noise && st.peak > 0 && g[i0] > 0;
    if (!st.clear) return st;
    var top = g[i0];
    var up10 = crossUp(t_ms, g, 0.1 * top, i0), up90 = crossUp(t_ms, g, 0.9 * top, i0);
    var up50 = crossUp(t_ms, g, 0.5 * top, i0), down50 = crossDown(t_ms, g, 0.5 * top, i0);
    if (up10 !== null && up90 !== null) st.rise_ms = up90 - up10;
    if (up50 !== null && down50 !== null) st.width_ms = down50 - up50;
    return st;
  }

  // Zahl der Abtastungen im Vorlauf: alles bis 1 ms vor der Ausloesung, bei sehr kurzem Vorlauf das erste Zehntel
  function baseEndOf(t_us) {
    var end = 0;
    while (end < t_us.length && t_us[end] < BASE_END_US) end++;
    return end < 16 ? Math.max(1, Math.floor(t_us.length / 10)) : end;
  }
  // Was ausgewertet wird: je Eingang eine Kurve auf gemeinsamer Zeitachse, dazu ihre Abtastrate. Meist ist das die
  // Aufnahme selbst. Versetzte Kanaele (Kopfzeile versatz=2) werden hier zusammengesetzt: Kanal 1 und 2 haengen am
  // selben Messstreifen, Kanal 2 ist versatz_us (minus eine halbe Abtastperiode) neben t_us abgetastet; beide
  // zusammen ergeben eine Kurve mit der doppelten Abtastrate, einen eigenen Kanal 2 gibt es dann nicht (k2_uV null).
  // Jeder Kanal hat seinen eigenen Ruhepegel (Bruecke und Wandler), die Werte von Kanal 2 werden auf den von Kanal 1
  // gesetzt; sonst laege die Kurve im Zickzack. Die Verstaerkungen weichen um einige Promille ab, das bleibt stehen.
  // reason nennt den Grund, wenn sich nichts zusammensetzen laesst; dann zaehlt nur Kanal 1.
  function curvesOf(c) {
    var hd = c.header || {}, n = c.t_us.length;
    var x = { t_us: c.t_us, k1_uV: c.k1_uV, k2_uV: c.k2_uV, exc_V: c.exc_V, pz_mV: c.pz_mV, merged: false, reason: null,
              rate: hd.rate_sps > 0 ? hd.rate_sps : n > 1 ? 1e6 / (c.t_us[1] - c.t_us[0]) : RATES[1].sps };
    if (hd.versatz !== 2) return x;
    x.k2_uV = null;
    var T = 1e6 / x.rate, off = hd.versatz_us, baseEnd = baseEndOf(c.t_us);
    var b1 = median(c.k1_uV, 0, baseEnd), b2 = median(c.k2_uV, 0, baseEnd);
    var noise = function (a) { return rms(a, 0, baseEnd, mean(a, 0, baseEnd)); };
    if (!(n > 4) || !(Math.abs(off + T / 2) < 0.01 * T)) x.reason = t('an.shiftUnknown');
    else if (atRail(b2)) x.reason = t('an.shiftOpen');
    // Ab der 1,7-fachen Streuung macht Kanal 2 die gemeinsame Kurve schlechter als Kanal 1 allein
    else if (noise(c.k2_uV) > 2 * noise(c.k1_uV)) x.reason = t('an.shiftNoisy', { n: fmt(noise(c.k2_uV), 0), n1: fmt(noise(c.k1_uV), 0) });
    if (x.reason) return x;
    // abwechselnd ein Wert von Kanal 2 und einer von Kanal 1
    function interleave(shifted, a) {
      var out = new Float64Array(2 * n);
      for (var i = 0; i < n; i++) { out[2 * i] = shifted(i); out[2 * i + 1] = a[i]; }
      return out;
    }
    // Brueckenspannung und Piezokanal gibt es nur zu t_us: dazwischen das Mittel der Nachbarn
    function between(a) { return interleave(function (i) { return i > 0 ? (a[i - 1] + a[i]) / 2 : a[0]; }, a); }
    x.t_us = interleave(function (i) { return c.t_us[i] + off; }, c.t_us);
    x.k1_uV = interleave(function (i) { return c.k2_uV[i] - b2 + b1; }, c.k1_uV);
    x.exc_V = between(c.exc_V);
    x.pz_mV = between(c.pz_mV);
    x.rate *= 2;
    x.merged = true;
    return x;
  }
  // Passen versetzte Kanaele zusammen? Kanal 2 wird mit der Kurve von Kanal 1 verglichen, zwischen dessen Werten
  // kubisch interpoliert: k2 = gain · k1 + time · Steigung, kleinste Quadrate ueber den Schuss. gain ist das Verhaeltnis
  // der Signalhoehen (Soll 1), time_us die Abweichung vom eingestellten Versatz (Soll 0); dazu ihre Streuungen.
  // Verglichen werden beide Kurven geglaettet: aus Einzelwerten waere die Steigung so verrauscht, dass die Rechnung
  // einen Zeitfehler viel zu klein angibt. Geglaettete Nachbarwerte sind nicht unabhaengig; die Streuungen sind
  // deshalb um die Wurzel aus der Breite des Mittels groesser, als die Ausgleichsrechnung allein ergibt.
  // Steht in keinem der beiden Kanaele ein klares Signal, gibt es nichts zu vergleichen: null.
  function compareShifted(c) {
    var rate = c.header.rate_sps, T = 1e6 / rate, baseEnd = baseEndOf(c.t_us), width = 2 * smoothHalf(rate) + 1;
    var st1 = channelStats(c.k1_uV, -1, baseEnd), st2 = channelStats(c.k2_uV, -1, baseEnd);
    var a = smooth(st1.signal, rate), b = smooth(st2.signal, rate), seen = false;
    var mm = 0, md = 0, dd = 0, my = 0, dy = 0, yy = 0, n = 0;
    for (var i = 2; i < a.length - 1; i++) {
      if (c.t_us[i] < -300 || c.t_us[i] > 1000) continue;
      var m = (9 * (a[i - 1] + a[i]) - a[i - 2] - a[i + 1]) / 16, d = (a[i] - a[i - 1]) / T, y = b[i];
      if (a[i] > 5 * st1.noise || y > 5 * st2.noise) seen = true;
      mm += m * m; md += m * d; dd += d * d; my += m * y; dy += d * y; yy += y * y; n++;
    }
    var det = mm * dd - md * md;
    if (!seen || n < 8 || !(det > 0)) return null;
    var g = (my * dd - dy * md) / det, s = (dy * mm - my * md) / det;
    var v = Math.max(0, yy - g * my - s * dy) / (n - 2) * width;
    return { gain: g, gainSd: Math.sqrt(v * dd / det), time_us: s, timeSd_us: Math.sqrt(v * mm / det) };
  }

  // Auswertung einer Aufnahme. settings: die Waffe mit k, E, nu, axial, bore_mm, outer_mm, inner_mm, case_wall_mm,
  // case_yield (alles optional; ohne Laufmasse gibt es keinen Druck)
  function analyse(c, settings) {
    var s = settings || {};
    var hd = c.header || {};
    var x = curvesOf(c), rate = x.rate, n = x.t_us.length;         // ab hier: x die Kurven, c die Aufnahme des Geraets
    var t_ms = new Float64Array(n);
    var baseEnd = baseEndOf(x.t_us), from = -1, to = -1;
    for (var i = 0; i < n; i++) {
      t_ms[i] = x.t_us[i] / 1000;
      if (x.t_us[i] >= PEAK_FROM_US && x.t_us[i] <= PEAK_TO_US) { if (from < 0) from = i; to = i; }
    }
    // Kanal 1 wird im Fenster nach der Ausloesung gelesen (sie kommt von diesem Kanal). Kanal 2 sitzt weiter vorn
    // am Lauf und erreicht seine Spitze spaeter: dort zaehlt die ganze Aufnahme.
    var k1 = readPeak(channelStats(x.k1_uV, -1, baseEnd), t_ms, rate, from, to);
    var k2 = x.k2_uV ? readPeak(channelStats(x.k2_uV, -1, baseEnd), t_ms, rate, 0, n - 1) : { clear: false };
    var pz = channelStats(x.pz_mV, 1, baseEnd);
    var exc = mean(x.exc_V, 0, baseEnd);
    // die hoechste Stelle der ganzen Aufnahme liegt nicht dort, wo die Spitze gesucht wird (etwa nach einer
    // Ausloesung ueber die Piezofolie): dann ist die Lesung von Kanal 1 nicht die Spitze des Schusses
    var iTop = 0;
    for (i = 1; i < n; i++) if (k1.smooth[i] > k1.smooth[iTop]) iTop = i;
    k1.outside = n > 0 && (iTop < from || iTop > to) && k1.smooth[iTop] > 5 * k1.noise;
    var k = s.k > 0 ? s.k : DEFAULTS.k, E = s.E > 0 ? s.E : DEFAULTS.E, nu = s.nu > 0 ? s.nu : DEFAULTS.nu;
    var axial = axialShare(s), share = caseShare(s);
    // Die Huelse liegt an, solange Kanal 1 klar ueber dem Rauschen steht: der zusammenhaengende Bereich um die
    // Spitze. Davor und danach ist ihr Anteil nicht bekannt und wird nicht zugeschlagen.
    var seat = { from: 0, to: -1 };
    if (k1.clear && share > 0) {
      seat.from = seat.to = k1.iPeak;
      while (seat.from > 0 && k1.signal[seat.from - 1] > 5 * k1.noise) seat.from--;
      while (seat.to < n - 1 && k1.signal[seat.to + 1] > 5 * k1.noise) seat.to++;
    }
    // Umrechnung beliebiger Brueckenwerte (µV, Ruhepegel abgezogen) in die Anzeigeeinheiten
    function toStrain(uV) { return strainFromSignal(uV, exc, k); }
    function wallPressure(uV) { return pressureFromStrain(toStrain(uV), E, s.outer_mm, s.inner_mm, nu, axial); }
    // Gasdruck: Druck auf die Lagerwand, fuer die Abtastung i im Bereich seat dazu der Anteil der Huelse
    function toPressure(uV, i) { return wallPressure(uV) + (i >= seat.from && i <= seat.to ? share : 0); }

    k1.saturated = c.k1_uV.some(atRail) || (x.merged && c.k2_uV.some(atRail));
    // ein Kanal ohne Streifen steht dauerhaft am Anschlag: dann nicht anzeigen
    k1.connected = !atRail(k1.baseline);
    k2.connected = !!x.k2_uV && !atRail(k2.baseline);
    // der Piezokanal zeigt je nach Polung der Folie nach oben oder unten: die groessere Auslenkung zaehlt
    pz.sign = Math.abs(pz.min) > pz.max ? -1 : 1;
    pz.extreme = pz.sign < 0 ? pz.min : pz.max;
    pz.connected = Math.abs(pz.extreme) > 10 * pz.noise && Math.abs(pz.extreme) > 0.5;

    var reasons = [];
    if (hd.samples && hd.samples !== c.t_us.length) reasons.push(t('an.incomplete', { n: c.t_us.length, total: hd.samples }));
    // verloren < 0 meldete nur die Firmware vor 2026-11-28.2, wenn die ausloesende Abtastung spaet abgeholt wurde:
    // ihr Zeitstempel lag dann eine Abtastung daneben, es fehlte nichts
    if (hd.verloren > 0) reasons.push(tn('an.lost', hd.verloren));
    // late2: mehr als zwei Abtastperioden nach der vorigen abgeholt; der Wandler puffert zwei Werte, das ist knapp
    if (hd.late2) reasons.push(tn('an.late2', hd.late2));
    // late (mehr als 1,5 Perioden) ist fuer sich nur ein Hinweis: der Wandler tastet im eigenen Takt ab
    var notes = [];
    if (hd.late && !hd.late2 && !(hd.verloren > 0)) notes.push(tn('an.late', hd.late));
    if (hd.rahmenfehler) reasons.push(t('an.frames', { n: hd.rahmenfehler }));
    if (hd.register_fehler) reasons.push(t('an.registers'));
    if (!k1.connected) reasons.push(t('an.rail'));
    else if (k1.saturated) reasons.push(t('an.saturated'));
    if (k1.connected && (exc < EXC_MIN_V || exc > EXC_MAX_V)) reasons.push(t('an.exc', { v: fmt(exc, 3) }));
    if (k1.connected && k1.outside) reasons.push(t('an.peakOutside', { from: fmt(PEAK_FROM_US / 1000, 1), to: fmt(PEAK_TO_US / 1000, 1) }));
    if (x.reason && k1.connected) reasons.push(x.reason);
    if (x.merged && k1.connected) notes.push(t('an.shifted', { rate: fmtKsps(rate) }));
    // Beanstandet wird nur, was deutlich ueber der Streuung des Vergleichs liegt: eine Abweichung um mehr als eine halbe
    // Abtastperiode (die Werte von Kanal 2 gehoeren dann in eine andere Luecke) oder um mehr als 5 % in der Hoehe
    // Auch wenn die gemeinsame Kurve keine Spitze zeigt: ein Kanal 2 ohne Signal kann sie verdecken
    var shift = x.merged && k1.connected ? compareShifted(c) : null;
    if (shift) {
      var off = function (v, limit, sd) { return Math.abs(v) > Math.max(limit, 4 * sd); };
      if (off(shift.time_us, 1e6 / rate, shift.timeSd_us)) reasons.push(t('an.shiftTime', { us: fmt(shift.time_us, 0) }));   // rate ist schon die doppelte
      if (off(shift.gain - 1, 0.05, shift.gainSd)) reasons.push(t('an.shiftGain', { p: fmt((shift.gain - 1) * 100, 0) }));
    }
    // die eine Warnung, die die Firmware an eine Aufnahme haengt, in der eingestellten Sprache; anderes im Wortlaut
    if (c.warning && !reasons.length) {
      reasons.push(t('an.deviceSays', { text: c.warning.indexOf('WARNUNG: Aufnahme nicht einwandfrei') === 0 ? t('an.warnNotClean') : c.warning }));
    }

    // Das Polynom, aus dem die Spitze von Kanal 1 gelesen ist, als Kurvenstueck zum Zeichnen: {t_ms, uV}, alle 8 µs
    // ueber die Werte, durch die es gelegt wurde; iPeak gehoert zu allen seinen Punkten (Anteil der Huelse)
    function fitCurve() {
      var out = { t_ms: [], uV: [], i: k1.iPeak, tTop_ms: NaN };
      if (!k1.clear) return out;
      var span = Math.floor(k1.fit.span_us / 8) * 8;
      for (var us = -span; us <= span; us += 8) {
        out.t_ms.push(k1.tPeak_ms + us / 1000);
        out.uV.push(polyAt(k1.fit.coef, us / FIT_US));
      }
      out.tTop_ms = k1.tPeak_ms + k1.fit.offset_us / 1000;
      return out;
    }

    return {
      t_ms: t_ms, n: n, exc_V: exc, rate_sps: rate,
      shift: shift,                               // Vergleich der versetzten Kanaele oder null
      k1: k1, k2: k2, pz: pz,
      strain_ue: k1.clear ? toStrain(k1.peak) : NaN,
      pressure_bar: k1.clear ? toPressure(k1.peak, k1.iPeak) : NaN,     // Gasdruck an der Spitze
      fitCurve: fitCurve,
      caseShare_bar: seat.to >= seat.from ? share : 0,                  // davon traegt die Huelse
      hasPressure: isFinite(wallPressure(1)),     // Laufmasse eingetragen: Anzeige in bar moeglich
      ok: reasons.length === 0, reasons: reasons, notes: notes,
      toStrain: toStrain, toPressure: toPressure
    };
  }

  // ---- Urteile ueber Selbsttest und Kalibriersprung ----
  // Zeilen {name, value, expected, verdict}; verdict: true = in Ordnung, false = auffaellig, Text = Hinweis
  function selftestRows(r) {
    var rate = r.rate_soll || 31250, exp = rateFor(rate), u = r.uebertragung || {}, rows = [];
    function row(name, value, expected, verdict) { rows.push({ name: name, value: value, expected: expected, verdict: verdict }); }
    row(t('st.rate'), t('st.perS', { v: fmt(r.rate_ist, 1) }), fmt(rate, 1), Math.abs(r.rate_ist / rate - 1) < 0.003);
    row(t('st.late'), fmt(r.late, 0), '0', r.late === 0);
    row(t('st.transfer'), fmt((u.crc_fehler || 0) + (u.status_fehler || 0) + (u.register_fehler || 0), 0), '0',
        u.crc_fehler === 0 && u.status_fehler === 0 && u.register_fehler === 0);
    [[1, r.kanal1], [2, r.kanal2]].forEach(function (ch) {
      var name = t('st.ch', { n: ch[0] }), k = ch[1];
      if (!k) return;
      if (atRail(k.ruhe_uV)) { row(name, t('st.open'), t('st.openExpected'), t('st.noGauge')); return; }
      row(t('st.noise', { name: name }), fmt(k.rauschen_uV, 2) + ' µV', t('st.about', { v: fmt(exp.noise_uV, 1) }), k.rauschen_uV <= 2 * exp.noise_uV);
      row(t('st.baseline', { name: name }), fmt(k.ruhe_uV, 0) + ' µV', t('st.within'), Math.abs(k.ruhe_uV) < 20000);
    });
    if (r.kanal1) {
      row(t('st.exc'), fmt(r.kanal1.bruecke_V, 3) + ' V', t('st.excExpected'),
          r.kanal1.bruecke_V > EXC_MAX_V ? t('st.excNoGauge') : r.kanal1.bruecke_V >= EXC_MIN_V);
    }
    if (r.piezo) {
      // der Erwartungswert gilt fuer Verstaerkung 1; bei hoeherer Verstaerkung nur grob pruefen
      row(t('st.noise', { name: t('st.pz') }), fmt(r.piezo.rauschen_uV, 1) + ' µV', t('st.about', { v: exp.pzNoise_uV }),
          r.piezo.rauschen_uV <= 2 * exp.pzNoise_uV * (r.piezo.verstaerkung === 1 ? 1 : 100));
      row(t('st.baseline', { name: t('st.pz') }), fmt(r.piezo.ruhe_mV, 2) + ' mV', t('st.fewMv'), Math.abs(r.piezo.ruhe_mV) < 50);
    }
    row(t('st.supply'), fmt(r.vbat_V, 2) + ' V', t('st.supplyExpected'), r.vbat_V > 3.5);
    return rows;
  }
  function calRow(r) {
    return {
      name: t('cal.name', { n: r.kanal }),
      value: t('cal.value', { v: fmt(r.sprung_uV, 1), d: fmt(r.abweichung_prozent, 2) }),
      expected: t('cal.expected'),
      verdict: r.bruecke_V > EXC_MAX_V ? t('st.noGauge') : Math.abs(r.abweichung_prozent) <= 1
    };
  }

  // ---- Dateien ----
  // Aufnahme als Text: die Zeilen des Geraets unveraendert, dazu nach der Kopfzeile eine Zeile "# stand {json}"
  // mit den Angaben zum Schuss. Jede Zeile mit "#" ist fuer andere Programme ein Kommentar.
  function captureFileText(rawLines, meta) {
    return [rawLines[0], STAND_LINE + JSON.stringify(meta)].concat(rawLines.slice(1)).join('\n') + '\n';
  }

  function csvField(v) {
    if (v === null || v === undefined || (typeof v === 'number' && !isFinite(v))) return '';
    var s = String(v);
    return /[",\n;]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }
  // Tabelle aller Schuesse einer Sitzung; rows: [{nr, zeit, bezeichnung, v0_mps, ..., datei}]
  function sessionTableCsv(rows) {
    var cols = ['schuss', 'zeit', 'bezeichnung', 'v0_mps', 'pulver', 'pulver_gr', 'geschoss', 'geschoss_gr', 'patronenlaenge_mm',
                'temperatur_C', 'spitze_uV', 'dehnung_ue', 'druck_bar', 'huelse_bar', 'anstieg_ms',
                'breite_ms', 'rate_sps', 'bruecke_V', 'guete', 'hinweise', 'notiz', 'waffe', 'datei'];
    var out = [cols.join(',')];
    rows.forEach(function (r) { out.push(cols.map(function (c) { return csvField(r[c]); }).join(',')); });
    return out.join('\n') + '\n';
  }

  function fileName(nr) { return 'schuss_' + String(nr).padStart(3, '0') + '.csv'; }

  // Zahl mit dem Dezimaltrennzeichen der Sprache (Komma oder Punkt), ohne Tausendertrennung; "–" fuer fehlende Werte
  function fmt(v, digits) {
    if (v === null || v === undefined || !isFinite(v)) return '–';
    return v.toFixed(digits === undefined ? 0 : digits).replace('.', L.decimal()).replace(/^-/, '−');
  }

  // Abtastrate in kSPS mit so vielen Stellen wie noetig: 31,25, 62,5, 125
  function fmtKsps(sps) { return fmt(sps / 1000, sps % 1000 === 0 ? 0 : sps % 100 === 0 ? 1 : 2); }

  // ---- Nachgebildetes Geraet zum Ausprobieren ohne Platine ----
  // Verhaelt sich an der Schnittstelle wie die Firmware: write(zeile) hinein, onData(text) heraus.
  function DemoDevice(options) {
    var o = options || {};
    var self = this;
    var seed = o.seed || 12345;
    var delay = o.delay === undefined ? 1 : o.delay;       // 0 = alles sofort (Tests)
    var st = { rate: RATES[1], versatz: 1, thr: 100, pzgain: 1, pzthr: 0, armed: false, samples: 100000, last: null };
    var timers = [];
    this.onData = function () {};

    function rnd() { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }
    function gauss() { return Math.sqrt(-2 * Math.log(rnd() + 1e-12)) * Math.cos(2 * Math.PI * rnd()); }
    function out(text) { self.onData(text + '\r\n'); }
    function later(ms, fn) { if (!delay) fn(); else timers.push(setTimeout(fn, ms * delay)); }
    function status() {
      st.samples += 31250;
      out('rate_sps=' + st.rate.sps.toFixed(1) + ' osr=' + st.rate.osr + ' versatz=' + st.versatz + ' armed=' + (st.armed ? 1 : 0) + ' threshold_uV=' + st.thr +
          ' pzgain=' + st.pzgain + ' pzthr_mV=' + st.pzthr.toFixed(1) + ' vbat_V=4.15 samples=' + st.samples +
          ' late=0 max_gap_us=' + Math.round(1.2e6 / st.rate.sps) + ' crc_fehler=0 status_fehler=0 register_fehler=0' +
          ' fw=uebung id=P000000');
    }
    // Druckverlauf in Einheiten der Spitze: steiler Anstieg, langsamer Abfall
    function pulse(t_ms, rise) {
      if (t_ms <= 0) return 0;
      var x = t_ms / rise;
      return Math.pow(x, 2.2) * Math.exp(2.2 * (1 - x));
    }
    function capture() {
      var r = st.rate.sps, pre = Math.floor(0.020 * r), post = Math.floor(0.060 * r), dt = 1e6 / r;
      var noise = st.rate.noise_uV, shift_us = st.versatz === 2 ? -dt / 2 : 0;
      var peak = 640 + rnd() * 120, t0 = -0.25;       // die Schwelle wird kurz nach Beginn des Anstiegs erreicht
      var lines = [CAPTURE_START + ' v2 rate_sps=' + r.toFixed(1) + ' osr=' + st.rate.osr + ' gain=32 pzgain=' + st.pzgain +
        ' piezo_cf_nF=100 samples=' + (pre + post) + ' pre=' + pre + ' vbat_V=4.14 versatz=' + st.versatz + ' versatz_us=' + shift_us.toFixed(3) + ' rate_ist=' + r.toFixed(1) +
        ' verloren=0 late=0 late2=0 rahmenfehler=0 register_fehler=0 fw=uebung id=P000000',
        '# t_us,kanal1_uV,kanal2_uV,bruecke_V,piezo_mV   (Rohwerte, Ruhepegel nicht abgezogen; Ladung in pC = -piezo_mV x piezo_cf_nF)'];
      for (var i = 0; i < pre + post; i++) {
        var t = (i - pre) * dt / 1000;
        var p = pulse(t - t0, 0.42);
        var k1 = -2710 - peak * p + noise * gauss();
        // Kanal 2: ein zweiter Streifen weiter vorn am Lauf oder, versetzt, derselbe eine halbe Abtastperiode frueher
        var s2 = shift_us ? pulse(t + shift_us / 1000 - t0, 0.42) : 0.22 * pulse(t - t0 - 1.15, 0.12) + 0.1 * (t > t0 + 1.15 ? Math.exp(-(t - t0 - 1.15) / 0.8) : 0);
        var k2 = -2590 - peak * s2 + noise * gauss();
        var pz = -0.38 + 160 * p + 0.021 * gauss();
        lines.push(((i - pre) * dt).toFixed(1) + ',' + k1.toFixed(2) + ',' + k2.toFixed(2) + ',' + (1.8512 + 0.0002 * gauss()).toFixed(4) + ',' + pz.toFixed(4));
      }
      lines.push(CAPTURE_END);
      st.last = lines;
      return lines;
    }
    function send(lines) {
      if (!delay) { self.onData(lines.join('\r\n') + '\r\n'); return; }
      var i = 0;
      (function chunk() {
        self.onData(lines.slice(i, i + 400).join('\r\n') + '\r\n');
        i += 400;
        if (i < lines.length) timers.push(setTimeout(chunk, 40 * delay));
      })();
    }
    this.fire = function () {                          // Schuss ausloesen (nur wenn scharf)
      if (!st.armed) return;
      st.armed = false;
      send(capture());
    };
    function busy() {
      if (st.armed) out("nicht moeglich, solange scharf (erst 'disarm')");
      return st.armed;
    }
    this.close = function () { timers.forEach(clearTimeout); timers = []; };
    this.write = function (line) {
      var parts = line.trim().split(/\s+/), cmd = parts[0], arg = Number(parts[1]);
      if (cmd === 'status') status();
      else if (cmd === 'selftest') {
        later(600, function () {
          var r = st.rate.sps, n = st.rate.noise_uV + 0.1;
          out('selftest rate_soll=' + r.toFixed(1) + ' rate_ist=' + (r + 0.4).toFixed(1) + ' late=0 max_gap_us=' + Math.round(1.2e6 / r) + ' vbat_V=4.15');
          out('  uebertragung crc_fehler=0 status_fehler=0 register_fehler=0   (alle 0 erwartet)');
          out('  kanal1 ruhe_uV=-2710.4 rauschen_uV=' + n.toFixed(2) + ' bruecke_V=1.8512 abgleich_ppm=-1464');
          out('  kanal2 ruhe_uV=-2590.1 rauschen_uV=' + (n + 0.1).toFixed(2) + ' bruecke_V=1.8512 abgleich_ppm=-1399');
          out('  piezo ruhe_mV=-0.380 rauschen_uV=20.4 verstaerkung=' + st.pzgain);
          out('  erwartet: rauschen ca. 3,4 uV (31 kSPS) / 5,6 uV (62 kSPS), bruecke ca. 1,85 V, late = 0');
          out('  piezo: ruhe wenige mV, rauschen ca. 21 uV (Verstaerkung 1, 31 kSPS) / 75 uV (62 kSPS)');
        });
      } else if (cmd === 'cal') {
        if (busy()) return;
        later(300, function () {
          out('cal kanal=' + (arg === 2 ? 2 : 1) + ' sprung_uV=-1612.9 bruecke_V=1.8512 verhaeltnis=-0.000871 soll=-0.000868 abweichung_prozent=0.38');
        });
      } else if (cmd === 'rate') {
        if (busy()) return;
        var wanted = RATES.filter(function (x) { return x.arg === arg; })[0];
        if (wanted) { st.rate = wanted; later(60, status); }
        else out('rate 15, 31 oder 62');
      } else if (cmd === 'versatz') {
        if (busy()) return;
        if (arg === 1 || arg === 2) { st.versatz = arg; later(60, status); } else out('versatz 1 oder 2');
      } else if (cmd === 'thr') {
        if (arg >= 5 && arg <= 30000) { st.thr = arg; status(); } else out('thr <uV>: 5 bis 30000');
      } else if (cmd === 'pzthr') {
        if (arg >= 0 && arg <= 1000) { st.pzthr = arg; status(); } else out('pzthr <mV>: 0 (aus) bis 1000 bei dieser Verstaerkung');
      } else if (cmd === 'arm') {
        st.armed = true;
        out('scharf');
        if (o.autoFire !== false) later(2500, self.fire);
      } else if (cmd === 'disarm') { st.armed = false; out('entschaerft'); }
      else if (cmd === 'dump') { if (st.last) send(st.last); else out('keine Aufnahme'); }
      else if (cmd) out('Befehle: status, selftest, cal 1|2, rate 15|31|62, versatz 1|2, versatztest [cal], thr <uV>, pzgain <n>, pzthr <mV>, arm, disarm, dump; Fehlersuche: raw, reg, init, perf');
    };
  }

  return {
    CAPTURE_START: CAPTURE_START, CAPTURE_END: CAPTURE_END, FULL_SCALE_UV: FULL_SCALE_UV, THR_UV: THR_UV, DEFAULTS: DEFAULTS,
    RATES: RATES, rateFor: rateFor, selftestRows: selftestRows, calRow: calRow, axialShare: axialShare, caseShare: caseShare,
    parseKeyValues: parseKeyValues, LineSplitter: LineSplitter, DeviceParser: DeviceParser,
    parseCaptureText: parseCaptureText, analyse: analyse, fitPeak: fitPeak, strainFromSignal: strainFromSignal,
    pressureFromStrain: pressureFromStrain, captureFileText: captureFileText, sessionTableCsv: sessionTableCsv,
    fileName: fileName, fmt: fmt, fmtKsps: fmtKsps, DemoDevice: DemoDevice
  };
});
