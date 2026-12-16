// Tests fuer core.js und i18n.js:  node stand/test/test_core.js
// Die Datei aufnahme_platine1_31k.csv ist eine echte Aufnahme der ersten Platine vom 27.11.2026
// (ohne Messstreifen, ausgeloest auf das Rauschen des Piezokanals).
'use strict';
const fs = require('fs');
const path = require('path');
const BT = require('../core.js');
const L = require('../i18n.js');

let failed = 0;
function check(name, cond, info) {
  if (!cond) failed++;
  console.log((cond ? 'ok     ' : 'FEHLER ') + name + (cond || info === undefined ? '' : '   -> ' + info));
}
const near = (a, b, tol) => Math.abs(a - b) <= tol;

// ---- echte Aufnahme ----
const text = fs.readFileSync(path.join(__dirname, 'aufnahme_platine1_31k.csv'), 'utf8');
const real = BT.parseCaptureText(text);
check('echte Aufnahme: gelesen', !!real);
check('echte Aufnahme: 2500 Abtastungen', real.t_us.length === 2500, real.t_us.length);
check('echte Aufnahme: Kopf', real.header.rate_sps === 31250 && real.header.samples === 2500 && real.header.pre === 625 &&
  real.header.verloren === 0 && real.header.late === 0, JSON.stringify(real.header));
check('echte Aufnahme: Zeitachse', real.t_us[0] === -20000 && real.t_us[625] === 0 && near(real.t_us[2499], 59968, 0.01));
const ra = BT.analyse(real, {});
check('echte Aufnahme: Kanal 1 ohne Streifen erkannt', !ra.ok && !ra.k1.connected && /Kanal 1 steht am Anschlag/.test(ra.reasons.join('|')), ra.reasons.join('|'));
check('echte Aufnahme: Brückenspannung 2,245 V', near(ra.exc_V, 2.245, 0.002), ra.exc_V);
check('echte Aufnahme: Piezo-Rauschen etwa 20 µV', near(ra.pz.noise * 1000, 20.5, 3), ra.pz.noise * 1000);
check('echte Aufnahme: kein Druckwert ohne Signal', isNaN(ra.strain_ue) && isNaN(ra.pressure_bar));
check('ohne Laufmaße keine Anzeige in bar', ra.hasPressure === false && BT.analyse(real, { outer_mm: 30, inner_mm: 12 }).hasPressure === true);

// ---- Hinweise aus der Kopfzeile: verspaetet ist nicht verloren ----
const head = h => BT.analyse(Object.assign({}, real, { header: Object.assign({}, real.header, h) }), {}).reasons.join('|');
const note = h => BT.analyse(Object.assign({}, real, { header: Object.assign({}, real.header, h) }), {}).notes.join('|');
check('etwas spät abgeholt ist nur ein Hinweis', !/spät|verloren|-1/.test(head({ late: 1, late2: 0, verloren: 0 })) && /^1 Abtastung wurde etwas spät abgeholt/.test(note({ late: 1, late2: 0 })) &&
  !/spät|verloren|-1/.test(head({ late: 1, verloren: -1 })) && note({}) === '', head({ late: 1 }) + ' / ' + note({ late: 1 }));
check('sehr spät abgeholt oder verloren: prüfen', /^1 Abtastung verloren\|1 Abtastung sehr spät abgeholt, knapp am Verlust\|/.test(head({ late: 3, late2: 1, verloren: 1 })) &&
  note({ late: 3, late2: 1, verloren: 1 }) === '' && /^2 Abtastungen sehr spät/.test(head({ late: 2, late2: 2 })), head({ late: 3, late2: 1, verloren: 1 }));

// ---- Zeilen zerlegen ----
const got = [];
const sp = new BT.LineSplitter(l => got.push(l));
sp.push('abc\r\nde'); sp.push('f\r'); sp.push('\nghi'); sp.push('\r\n');
check('Zeilen über Blockgrenzen', got.join('|') === 'abc|def|ghi', got.join('|'));

// ---- Formeln ----
check('Dehnung aus Kalibriersprung (1737 µε bei k = 2)', near(BT.strainFromSignal(8.68e-4 * 1.85e6, 1.85, 2), 1736, 1), BT.strainFromSignal(8.68e-4 * 1.85e6, 1.85, 2));
const p = BT.pressureFromStrain(740, 205000, 30, 12);
check('Druck aus Dehnung (Lamé)', near(p, 740e-6 * 205000 * (225 - 36) / (2 * 36) * 10, 1e-6) && near(p, 3982, 1), p);
check('Druck mit Längszug: Faktor 2 / (2 − ν · f)', near(BT.pressureFromStrain(740, 205000, 30, 12, 0.29, 0.55) / p, 2 / (2 - 0.29 * 0.55), 1e-12) &&
  BT.pressureFromStrain(740, 205000, 30, 12, 0.29, 0) === p);
check('Längszug-Anteil: eingetragen, aus den Durchmessern, sonst 0,5', BT.axialShare({ axial: 0.8, bore_mm: 7.82, inner_mm: 11.66 }) === 0.8 &&
  near(BT.axialShare({ axial: null, bore_mm: 7.82, inner_mm: 11.66 }), 0.5502, 0.0001) && BT.axialShare({}) === 0.5 && BT.axialShare({ axial: 7 }) === 1,
  BT.axialShare({ bore_mm: 7.82, inner_mm: 11.66 }));
check('Anteil der Hülse: Streckgrenze · Wand / Radius', near(BT.caseShare({ inner_mm: 11.66, case_wall_mm: 0.48 }), 350 * 0.48 / 5.59 * 10, 1e-9) &&
  near(BT.caseShare({ inner_mm: 11.66, case_wall_mm: 0.48, case_yield: 400 }), 343.5, 0.1) && BT.caseShare({ inner_mm: 11.66 }) === 0, BT.caseShare({ inner_mm: 11.66, case_wall_mm: 0.48 }));
check('Druck ohne Laufmaße: kein Wert', isNaN(BT.pressureFromStrain(740, 205000, undefined, undefined)) && isNaN(BT.pressureFromStrain(740, 205000, 10, 12)));

// ---- nachgebildetes Geraet ----
const ev = { status: [], armed: [], captures: [], selftest: [], cal: [], notice: [] };
const parser = new BT.DeviceParser({
  status: s => ev.status.push(s), armed: (a, why) => ev.armed.push(a + ':' + why), capture: c => ev.captures.push(c),
  selftest: s => ev.selftest.push(s), cal: c => ev.cal.push(c), notice: n => ev.notice.push(n)
});
const dev = new BT.DemoDevice({ delay: 0, seed: 7, autoFire: false });
const split = new BT.LineSplitter(l => parser.feed(l));
dev.onData = t => split.push(t);

dev.write('status');
check('Status nennt Platine und Firmware als Text', ev.status[0].id === 'P000000' && ev.status[0].fw === 'uebung', JSON.stringify(ev.status[0]));
check('Status', ev.status.length === 1 && ev.status[0].rate_sps === 31250 && ev.status[0].threshold_uV === 100 && ev.status[0].vbat_V === 4.15, JSON.stringify(ev.status[0]));
dev.write('selftest');
check('Selbsttest', ev.selftest.length === 1 && ev.selftest[0].rate_ist > 31000 && ev.selftest[0].kanal1.rauschen_uV === 3.5 &&
  ev.selftest[0].kanal1.bruecke_V === 1.8512 && ev.selftest[0].uebertragung.crc_fehler === 0 && ev.selftest[0].piezo.rauschen_uV === 20.4,
  JSON.stringify(ev.selftest[0]));
const rows = BT.selftestRows(ev.selftest[0]);
check('Selbsttest: alle Urteile in Ordnung', rows.length === 11 && rows.every(r => r.verdict === true), JSON.stringify(rows.filter(r => r.verdict !== true)));
const open = JSON.parse(JSON.stringify(ev.selftest[0]));
open.kanal1.ruhe_uV = -37500; open.kanal1.bruecke_V = 2.245; open.kanal2.rauschen_uV = 9;
const verdicts = {};
BT.selftestRows(open).forEach(r => { verdicts[r.name] = r.verdict; });
check('Selbsttest: fehlender Streifen und Rauschen erkannt', verdicts['Kanal 1'] === 'kein Streifen angeschlossen' &&
  verdicts['Brückenspannung'] === 'ohne Streifen etwa 2,24 V' && verdicts['Kanal 2: Rauschen'] === false, JSON.stringify(verdicts));
check('Abtastrate zuordnen', BT.rateFor(31250.4).arg === 31 && BT.rateFor(62499).osr === 64 && BT.rateFor(15625).noise_uV === 2.4);
dev.write('cal 1');
check('Kalibriersprung', ev.cal.length === 1 && ev.cal[0].kanal === 1 && ev.cal[0].abweichung_prozent === 0.38, JSON.stringify(ev.cal[0]));
check('Kalibriersprung: Urteil', BT.calRow(ev.cal[0]).verdict === true && BT.calRow(Object.assign({}, ev.cal[0], { abweichung_prozent: -3 })).verdict === false &&
  BT.calRow(Object.assign({}, ev.cal[0], { bruecke_V: 2.245 })).verdict === 'kein Streifen angeschlossen');
dev.write('arm');
check('scharf gemeldet', ev.armed.join(',') === 'true:befehl', ev.armed.join(','));
dev.write('cal 1');
check('gesperrter Befehl gemeldet', ev.notice.length === 1 && ev.notice[0].level === 'warn');
dev.fire();
check('Aufnahme empfangen, danach entschärft', ev.captures.length === 1 && ev.armed.join(',') === 'true:befehl,false:aufnahme', ev.armed.join(','));
const c = ev.captures[0];
const a = BT.analyse(c, { k: 2.1, E: 205000, outer_mm: 30, inner_mm: 12, axial: 0 });
check('nachgebildeter Schuss: sauber', a.ok, a.reasons.join('|'));
check('nachgebildeter Schuss: Spitze 640–760 µV', a.k1.peak > 630 && a.k1.peak < 770, a.k1.peak);
check('nachgebildeter Schuss: Rauschen etwa 3,4 µV', near(a.k1.noise, 3.4, 0.6), a.k1.noise);
check('nachgebildeter Schuss: Anstieg 0,15–0,4 ms', a.k1.rise_ms > 0.15 && a.k1.rise_ms < 0.4, a.k1.rise_ms);
check('nachgebildeter Schuss: Breite 0,5–1,5 ms', a.k1.width_ms > 0.5 && a.k1.width_ms < 1.5, a.k1.width_ms);
check('nachgebildeter Schuss: Dehnung passt zur Spitze', near(a.strain_ue, 4 * a.k1.peak / (2.1 * a.exc_V), 1e-9), a.strain_ue);
check('nachgebildeter Schuss: Druck passt zur Dehnung', near(a.pressure_bar, BT.pressureFromStrain(a.strain_ue, 205000, 30, 12), 1e-9), a.pressure_bar);
check('nachgebildeter Schuss: Kanal 2 und Piezo erkannt', a.k2.connected && a.pz.connected && a.k2.tPeak_ms > a.k1.tPeak_ms, a.k2.tPeak_ms + ' / ' + a.k1.tPeak_ms);
check('nachgebildeter Schuss: Folie schlägt nach oben aus', a.pz.sign === 1 && a.pz.extreme === a.pz.max && a.hasPressure, a.pz.sign);
check('nachgebildeter Schuss: die Spitze ist der Scheitel der Ausgleichskurve, nicht der höchste Einzelwert', a.k1.peak < a.k1.max && a.k1.peak > a.k1.smooth[a.k1.iPeak] &&
  a.k1.tPeak_ms >= -0.1 && a.k1.tPeak_ms <= 0.8 && !a.k1.outside, [a.k1.smooth[a.k1.iPeak], a.k1.peak, a.k1.max, a.k1.tPeak_ms]);
const arc = a.fitCurve();
check('nachgebildeter Schuss: Ausgleichskurve zum Zeichnen', arc.t_ms.length === 49 && near(arc.t_ms[24], a.k1.tPeak_ms, 1e-12) && near(arc.t_ms[48] - arc.t_ms[0], 0.384, 1e-9) &&
  near(Math.max(...arc.uV), a.k1.peak, 0.5) &&Math.abs(arc.tTop_ms - a.k1.tPeak_ms) <= 0.1 && arc.i === a.k1.iPeak, [arc.t_ms.length, Math.max(...arc.uV), a.k1.peak]);

// ---- Lesung der Spitze ----
// Ein Polynom 4. Grades trifft die Ausgleichskurve genau: Scheitel 300 µV, 37 µs nach der Abtastung i0
[15625, 31250, 62500].forEach(rate => {
  const dt = 1e6 / rate, i0 = 40, v = new Float64Array(81);
  for (let i = 0; i < v.length; i++) { const u = ((i - i0) * dt - 37) / 200; v[i] = 300 - 40 * u * u - 25 * u * u * u + 12 * u * u * u * u; }
  const f = BT.fitPeak(v, rate, i0);
  check('Spitze: Polynom wird getroffen, ' + rate + ' je s', !!f && near(f.value, 300, 1e-9) && f.offset_us === 37 && near(f.span_us, 192, 1e-9), f && [f.value, f.offset_us, f.span_us]);
  const n = Math.floor(200e-6 * rate);
  check('Spitze: keine Lesung, wenn die Werte nicht in der Aufnahme liegen, ' + rate + ' je s', BT.fitPeak(v, rate, n - 1) === null && BT.fitPeak(v, rate, v.length - n) === null &&
    BT.fitPeak(v, rate, n) !== null && BT.fitPeak(v, rate, v.length - n - 1) !== null);
});
// Eine gerechnete Aufnahme (nur Grundrechenarten und ganze Zufallszahlen, damit jede Sprache bitgleiche Werte
// bekommt). Die Sollwerte stammen aus einer zweiten, unabhaengigen Umsetzung derselben Vorschrift in Python.
function reference(rate, seed) {
  const pre = Math.floor(0.020 * rate), post = Math.floor(0.060 * rate), dt = 1e6 / rate, n = pre + post;
  const cap = { header: { rate_sps: rate, samples: n, pre: pre }, t_us: new Float64Array(n), k1_uV: new Float64Array(n), k2_uV: new Float64Array(n).fill(-2590),
                exc_V: new Float64Array(n), pz_mV: new Float64Array(n).fill(-0.38) };
  for (let i = 0; i < n; i++) {
    const t_us = (i - pre) * dt, x = (t_us / 1000 - -0.15) / 0.326;
    let p = 0;
    if (x > 0) { const d = 1 + x * x; p = 8 * (x * x * x) / (d * d * d); }
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    const noise = (seed / 4294967296 - 0.5) * 40;
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    cap.t_us[i] = t_us;
    cap.k1_uV[i] = -2710 - 310 * p + noise;
    cap.exc_V[i] = 1.8512 + (seed / 4294967296 - 0.5) * 0.0004;
  }
  return cap;
}
[{ rate: 15625, n: 1249, baseline: -2709.9695881735533, exc: 1.8511968369774339, i0: 315, smooth: 308.2975811606695, peak: 319.59504096995227, offset: 3,
   rise: 0.23233381279831342, width: 0.49997466377796995, bar: 2234.9923152418414, single: 314.0801045555254 },
 { rate: 31250, n: 2500, baseline: -2710.1885797735304, exc: 1.8511994260597406, i0: 631, smooth: 296.3405042489708, peak: 303.10286085120663, offset: -3,
   rise: 0.20324365391049576, width: 0.49520667713749816, bar: 2135.361998700383, single: 312.3357497039815 },
 { rate: 62500, n: 5000, baseline: -2710.3850704152137, exc: 1.8511993648708323, i0: 1261, smooth: 297.7917597782412, peak: 310.04865511042533, offset: -2,
   rise: 0.19847584723514589, width: 0.5268170786757379, bar: 2177.3209114524666, single: 320.07754179421863 }
].forEach(want => {
  const r = BT.analyse(reference(want.rate, 20261204), { k: 2.1, E: 205000, nu: 0.29, bore_mm: 7.82, outer_mm: 30, inner_mm: 12, case_wall_mm: 0.5 });
  const rel = (got, soll) => Math.abs(got / soll - 1) < 1e-9;
  check('Vergleichsaufnahme ' + want.rate + ' je s: Ruhepegel (Median) und Brückenspannung vor −1 ms', r.n === want.n && rel(r.k1.baseline, want.baseline) && rel(r.exc_V, want.exc),
    [r.n, r.k1.baseline, r.exc_V]);
  check('Vergleichsaufnahme ' + want.rate + ' je s: Stelle und Höhe der Spitze', r.ok && r.k1.iPeak === want.i0 && rel(r.k1.smooth[r.k1.iPeak], want.smooth) && rel(r.k1.peak, want.peak) &&
    r.k1.fit.offset_us === want.offset && rel(r.k1.max, want.single), [r.k1.iPeak, r.k1.smooth[r.k1.iPeak], r.k1.peak, r.k1.fit.offset_us, r.k1.max, r.reasons.join('|')]);
  check('Vergleichsaufnahme ' + want.rate + ' je s: Anstieg und Breite der geglätteten Kurve', rel(r.k1.rise_ms, want.rise) && rel(r.k1.width_ms, want.width), [r.k1.rise_ms, r.k1.width_ms]);
  check('Vergleichsaufnahme ' + want.rate + ' je s: Druck', rel(r.pressure_bar, want.bar), r.pressure_bar);
});
// Die Spitze wird nur im Fenster nach der Auslösung gelesen; liegt die Kurve woanders, sagt das Programm es
const moved = reference(31250, 20261204);
moved.k1_uV = Float64Array.from(moved.k1_uV, (v, i) => moved.k1_uV[Math.max(0, i - 100)]);       // 3,2 ms später
const late = BT.analyse(moved, {});
check('Spitze außerhalb des Fensters wird gemeldet', !late.ok && late.k1.outside && /^Die höchste Stelle von Kanal 1 liegt nicht zwischen −0,1 und 0,8 ms/.test(late.reasons.join('|')) &&
  !BT.analyse(reference(31250, 20261204), {}).k1.outside, late.reasons.join('|'));
const cut = reference(31250, 20261204);
['t_us', 'k1_uV', 'k2_uV', 'exc_V', 'pz_mV'].forEach(k => { cut[k] = cut[k].slice(0, 634); });      // endet 3 Abtastungen nach der Stelle der Spitze
const short = BT.analyse(cut, { outer_mm: 30, inner_mm: 12 });
check('keine ersatzweise Lesung, wenn die Aufnahme an der Spitze endet', !short.ok && !short.k1.clear && isNaN(short.k1.peak) && isNaN(short.pressure_bar) &&
  short.k1.rise_ms === null && short.fitCurve().t_ms.length === 0, [short.k1.peak, short.pressure_bar]);
// ---- Waffe mit Geschossdurchmesser und Hülse: Längszug und Anteil der Hülse ----
const gun = { k: 2.1, E: 205000, nu: 0.29, bore_mm: 7.82, outer_mm: 30, inner_mm: 12, case_wall_mm: 0.5 };
const g = BT.analyse(c, gun);
const wall = BT.pressureFromStrain(g.strain_ue, 205000, 30, 12, 0.29, BT.axialShare(gun));
check('mit Hülse: Spitze = Wanddruck + Anteil der Hülse', near(g.caseShare_bar, 350 * 0.5 / 5.75 * 10, 1e-9) && near(g.pressure_bar, wall + g.caseShare_bar, 1e-6) && wall > a.pressure_bar,
  [g.pressure_bar, wall, g.caseShare_bar]);
const iPk = g.k1.iPeak;
check('mit Hülse: Zuschlag nur, solange die Hülse anliegt', near(g.toPressure(g.k1.peak, iPk) - g.toPressure(g.k1.peak), g.caseShare_bar, 1e-9) &&
  near(g.toPressure(g.k1.signal[5], 5), wall * g.k1.signal[5] / g.k1.peak, 1e-6) && g.toPressure(0, iPk - 2) > 0.9 * g.caseShare_bar, g.toPressure(g.k1.signal[5], 5));
check('ohne Wandstärke kein Zuschlag', a.caseShare_bar === 0 && BT.analyse(real, gun).caseShare_bar === 0);
const flipped = BT.analyse(Object.assign({}, c, { pz_mV: c.pz_mV.map(v => -v) }), {});
check('umgepolte Folie erkannt', flipped.pz.sign === -1 && near(flipped.pz.extreme, -a.pz.extreme, 1e-9), flipped.pz.extreme);

dev.write('rate 62');
dev.write('arm'); dev.fire();
check('62 kSPS: 5000 Abtastungen', ev.captures[1].t_us.length === 5000 && ev.captures[1].header.rate_sps === 62500, ev.captures[1].t_us.length);

// ---- versetzte Kanaele: zwei Aufnahmen desselben Streifens ergeben eine mit doppelter Rate ----
// 31,25 kSPS, aus der Vergleichsaufnahme mit doppelter Rate: ihre ungeraden Werte sind Kanal 2 (eine halbe Periode frueher)
function shifted(offset2, gain2, slip) {
  const full = reference(62500, 20261204), n = full.t_us.length / 2, at = i => full.k1_uV[Math.min(2 * n - 1, Math.max(0, i))];
  const cap = { header: { rate_sps: 31250, samples: n, versatz: 2, versatz_us: -16 } };
  for (const k of ['t_us', 'k1_uV', 'k2_uV', 'exc_V', 'pz_mV']) cap[k] = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    cap.t_us[i] = full.t_us[2 * i]; cap.k1_uV[i] = at(2 * i); cap.exc_V[i] = full.exc_V[2 * i]; cap.pz_mV[i] = full.pz_mV[2 * i];
    cap.k2_uV[i] = -2710 + offset2 + gain2 * (at(2 * i - 1 + 2 * slip) + 2710);
  }
  return cap;
}
const full62 = BT.analyse(reference(62500, 20261204), gun), two = BT.analyse(shifted(180, 1, 0), gun);
check('versetzte Kanäle: eine Kurve mit doppelter Rate', two.ok && two.n === 5000 && two.rate_sps === 62500 && near(two.t_ms[1] - two.t_ms[0], 0.016, 1e-9) &&
  !two.k2.connected && two.k2.clear === false && /^Kanal 1 und 2 sind versetzt abgetastet und zu einer Kurve mit 62,5 kSPS zusammengesetzt$/.test(two.notes.join('|')),
  [two.n, two.rate_sps, two.reasons.join('|'), two.notes.join('|')]);
check('versetzte Kanäle: dieselbe Lesung wie eine Aufnahme mit doppelter Rate, trotz anderem Ruhepegel', near(two.k1.peak, full62.k1.peak, 1.5) && near(two.k1.tPeak_ms, full62.k1.tPeak_ms, 1e-9) &&
  near(two.k1.rise_ms, full62.k1.rise_ms, 0.002) && near(two.k1.width_ms, full62.k1.width_ms, 0.004), [two.k1.peak, full62.k1.peak, two.k1.tPeak_ms, full62.k1.tPeak_ms]);
check('versetzte Kanäle: Vergleich der Kanäle', two.shift && near(two.shift.gain, 1, 0.03) && Math.abs(two.shift.time_us) < 8 && full62.shift === null, JSON.stringify(two.shift));
const reasonsOf = cap => BT.analyse(cap, gun).reasons.join('|');
const slips = [1, -1].map(slip => reasonsOf(shifted(0, 1, slip))), weak = reasonsOf(shifted(0, 0.75, 0));
check('versetzte Kanäle: um eine Periode verrutscht wird gemeldet', slips.every(r => /^Versetzte Kanäle: Kanal 2 liegt −?\d+ µs neben dem eingestellten Versatz$/.test(r)), slips.join(' / '));
check('versetzte Kanäle: verschieden starkes Signal wird gemeldet', /^Versetzte Kanäle: Das Signal von Kanal 2 weicht um −2\d % von Kanal 1 ab/.test(weak), weak);
const loose = shifted(0, 1, 0);
loose.k2_uV.fill(-37500);
const alone = BT.analyse(loose, gun), odd = shifted(0, 1, 0);
odd.header.versatz_us = -5;
check('versetzte Kanäle: ohne Verbindung zu J4 zählt nur Kanal 1', alone.n === 2500 && alone.rate_sps === 31250 && alone.k1.clear && !alone.k2.connected && /J3 und J4 sind nicht verbunden/.test(alone.reasons.join('|')) &&
  /passt nicht zur Abtastrate/.test(reasonsOf(odd)) && BT.analyse(odd, gun).n === 2500, alone.reasons.join('|') + ' / ' + reasonsOf(odd));
const hum = shifted(0, 1, 0), flat = shifted(0, 0, 0);
hum.k2_uV.forEach((_, i) => { hum.k2_uV[i] = -2000 + 1000 * Math.sin(2 * Math.PI * 50 * hum.t_us[i] / 1e6); });
flat.k2_uV.forEach((_, i) => { flat.k2_uV[i] += (i * 7 % 11 - 5) * 3; });
const humA = BT.analyse(hum, gun), only1 = BT.analyse({ ...hum, header: { rate_sps: 31250, samples: hum.t_us.length } }, gun);
check('versetzte Kanäle: gestörter Kanal 2 verdirbt die Lesung nicht und wird gemeldet', !humA.ok && humA.k1.clear && humA.k1.peak === only1.k1.peak && humA.n === 2500 &&
  /^Versetzte Kanäle: Kanal 2 rauscht viel stärker als Kanal 1 \(72\d statt 1\d µV\)/.test(humA.reasons.join('|')), humA.reasons.join('|') + humA.k1.peak);
check('versetzte Kanäle: ruhiger Kanal 2 ohne Signal wird gemeldet', /Das Signal von Kanal 2 weicht um −(9\d|10\d) % von Kanal 1 ab/.test(reasonsOf(flat)), reasonsOf(flat));
const both62 = reference(62500, 20261204), full125 = reference(125000, 20261204);
both62.header.versatz = 2; both62.header.versatz_us = -8;
for (let i = 0; i < both62.t_us.length; i++) { both62.k1_uV[i] = full125.k1_uV[2 * i]; both62.k2_uV[i] = i ? full125.k1_uV[2 * i - 1] : full125.k1_uV[0]; }
const m125 = BT.analyse(both62, gun);
check('versetzte Kanäle: 2 × 62,5 kSPS, 25 Werte je Seite', m125.ok && m125.rate_sps === 125000 && near(m125.k1.fit.span_us, 200, 1e-9) && near(m125.k1.peak, BT.analyse(full125, gun).k1.peak, 1.5), [m125.k1.fit.span_us, m125.k1.peak, BT.analyse(full125, gun).k1.peak, m125.reasons.join('|')]);
check('ohne Versatz bleibt alles, wie es war', (() => { const x = reference(31250, 20261204), y = reference(31250, 20261204); y.header.versatz = 1; y.header.versatz_us = 0;
  const p = BT.analyse(x, gun), q = BT.analyse(y, gun); return p.k1.peak === q.k1.peak && p.n === q.n && q.notes.length === 0 && q.k2.connected; })());

// ---- abgelehnte Werte: das Geraet nennt den erlaubten Bereich, das Programm sagt es dem Nutzer ----
ev.notice.length = 0;
dev.write('thr 0.3'); dev.write('pzthr 5000'); dev.write('rate 40'); dev.write('thr 250');
check('abgelehnte Schwellen und Raten werden gemeldet', ev.notice.length === 3 && ev.notice.every(n => n.level === 'error') && /zwischen 5 und 30000 µV/.test(ev.notice[0].text) &&
  /sind 0 \(aus\) bis 1000 mV bei dieser Verstärkung erlaubt/.test(ev.notice[1].text) && /rate 15, 31 oder 62/.test(ev.notice[2].text) &&
  ev.status[ev.status.length - 1].threshold_uV === 250, ev.notice.map(n => n.text).join(' | '));

// ---- abgebrochene Verbindung: die halbe Aufnahme darf nicht in die naechste geraten ----
c.raw.slice(0, 40).forEach(l => parser.feed(l));
check('halbe Aufnahme läuft', parser.capturing() && ev.captures.length === 2);
parser.reset();
dev.write('status');
check('nach dem Zurücksetzen wird wieder normal gedeutet', !parser.capturing() && ev.status.length === 4 && ev.captures.length === 2, ev.status.length);

// ---- nachgebildetes Geraet mit versetzten Kanaelen ----
dev.write('rate 31'); dev.write('versatz 2');
check('nachgebildetes Gerät: Versatz im Zustand', ev.status[ev.status.length - 1].versatz === 2 && ev.status[0].versatz === 1, JSON.stringify(ev.status[ev.status.length - 1]));
dev.write('arm'); dev.fire();
const twoDemo = BT.analyse(ev.captures[2], {});
check('nachgebildetes Gerät: versetzte Aufnahme ist sauber', twoDemo.ok && twoDemo.n === 5000 && Math.abs(twoDemo.shift.time_us) < 4 && near(twoDemo.shift.gain, 1, 0.02), twoDemo.reasons.join('|') + JSON.stringify(twoDemo.shift));
dev.write('versatz 1');

// ---- Datei schreiben und wieder lesen ----
const meta = { schuss: 3, zeit: '2026-11-28T10:15:02', bezeichnung: 'N135 44,0 gr; "Test"', v0_mps: 812.5, notiz: 'Zeile\nzwei' };
const fileText = BT.captureFileText(c.raw, meta);
const back = BT.parseCaptureText(fileText);
check('Datei: Angaben zum Schuss bleiben erhalten', JSON.stringify(back.meta) === JSON.stringify(meta), JSON.stringify(back.meta));
check('Datei: Messwerte unverändert', back.t_us.length === c.t_us.length && back.k1_uV[700] === c.k1_uV[700] && back.pz_mV[1200] === c.pz_mV[1200]);
check('Datei: die Angaben stehen nicht unter den Zeilen des Geräts', back.raw.join('\n') === c.raw.join('\n'));
check('Datei: zweimal speichern verdoppelt die Angaben nicht', BT.captureFileText(back.raw, meta) === fileText);
check('Datei: erste Zeile bleibt die Kopfzeile des Geräts', fileText.split('\n')[0].indexOf('# bulltrace_lite v2') === 0 && fileText.split('\n')[1].indexOf('# stand {') === 0);
check('Dateiname', BT.fileName(7) === 'schuss_007.csv' && BT.fileName(123) === 'schuss_123.csv', BT.fileName(7));
const table = BT.sessionTableCsv([{ schuss: 1, zeit: 'x', bezeichnung: 'a,b "c"', v0_mps: 800, spitze_uV: NaN, hinweise: '', waffe: 'T3' }]);
check('Tabelle', table.split('\n')[0].split(',').length === 23 && table.split('\n')[1] === '1,x,"a,b ""c""",800' + ','.repeat(18) + 'T3,', table.split('\n')[1]);
check('Abtastrate in kSPS', [31250, 62500, 125000].map(BT.fmtKsps).join() === '31,25,62,5,125', [31250, 62500, 125000].map(BT.fmtKsps).join());
check('Zahlenformat', BT.fmt(1234.56, 1) === '1234,6' && BT.fmt(-0.5, 2) === '−0,50' && BT.fmt(NaN, 1) === '–');

// ---- Offline-Liste in sw.js: alles, was index.html und style.css laden ----
const dir = path.join(__dirname, '..');
const html = fs.readFileSync(path.join(dir, 'index.html'), 'utf8'), css = fs.readFileSync(path.join(dir, 'style.css'), 'utf8');
const needed = ['index.html'].concat(Array.from(html.matchAll(/(?:src|href)="([^"#:]+)"/g), m => m[1]), Array.from(css.matchAll(/url\('([^')]+)'\)/g), m => m[1]));
const listed = Array.from(fs.readFileSync(path.join(dir, 'sw.js'), 'utf8').match(/const FILES = \[([^\]]+)\]/)[1].matchAll(/'([^']+)'/g), m => m[1]);
check('Offline-Liste vollständig und ohne Karteileichen', needed.every(f => listed.includes(f)) && listed.every(f => needed.includes(f) && fs.existsSync(path.join(dir, f))),
  'fehlt: ' + needed.filter(f => !listed.includes(f)) + ' / zu viel: ' + listed.filter(f => !needed.includes(f)));

// ---- Sprache: beide Fassungen vollstaendig, jeder Schluessel benutzt, die Seite passt zur deutschen Fassung ----
const de = L.TEXT.de, en = L.TEXT.en;
const holes = k => (String(de[k]).match(/\{\w+\}/g) || []).sort().join() !== (String(en[k] || '').match(/\{\w+\}/g) || []).sort().join();
check('Sprache: dieselben Schlüssel in Deutsch und Englisch', Object.keys(de).join() === Object.keys(en).join(),
  'nur deutsch: ' + Object.keys(de).filter(k => !(k in en)) + ' / nur englisch: ' + Object.keys(en).filter(k => !(k in de)));
check('Sprache: kein leerer Text, dieselben Platzhalter', Object.keys(de).every(k => de[k] && en[k] && !holes(k)),
  Object.keys(de).filter(k => !de[k] || !en[k] || holes(k)).join(', '));
check('Sprache: Einzahl und Mehrzahl immer als Paar', Object.keys(de).filter(k => /\.(one|other)$/.test(k))
  .every(k => (k.replace(/\.(one|other)$/, '') + (/\.one$/.test(k) ? '.other' : '.one')) in de));
const unescape = x => x.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
const inHtml = Array.from(html.matchAll(/data-i18n(?:-[a-z-]+)?="([^"]+)"/g), m => m[1]);
check('Sprache: jeder Schlüssel der Seite ist bekannt', inHtml.length > 80 && inHtml.every(k => k in de), inHtml.filter(k => !(k in de)).join(', '));
const inline = Array.from(html.matchAll(/<[a-z0-9]+\b[^>]*\sdata-i18n="([^"]+)"[^>]*>([^<]*)</g), m => [m[1], unescape(m[2])]);
check('Sprache: der Text in index.html ist der deutsche', inline.length > 70 && inline.every(([k, text]) => de[k] === text),
  inline.filter(([k, text]) => de[k] !== text).map(([k]) => k).join(', '));
const attrs = Array.from(html.matchAll(/<[a-z0-9]+\b[^>]*>/g), m => m[0]).flatMap(tag =>
  Array.from(tag.matchAll(/data-i18n-([a-z-]+)="([^"]+)"/g), m => [m[2], (new RegExp('\\s' + m[1] + '="([^"]*)"').exec(tag) || [])[1]]));
check('Sprache: Attribute in index.html sind die deutschen', attrs.length >= 8 && attrs.every(([k, text]) => text !== undefined && de[k] === unescape(text)),
  attrs.filter(([k, text]) => text === undefined || de[k] !== unescape(text)).map(([k]) => k).join(', '));
// im Programmcode: jedes Wort in Hochkommas, das wie ein Schluessel aussieht (Gruppe.name), muss einer sein
const groups = new Set(Object.keys(de).map(k => k.split('.')[0]));
const plural = k => (k + '.one') in de && (k + '.other') in de;
const inCode = ['app.js', 'core.js', 'remote.js'].flatMap(f =>
  Array.from(fs.readFileSync(path.join(dir, f), 'utf8').matchAll(/'([a-z0-9]+\.[A-Za-z0-9.]+)'/g), m => m[1]).filter(k => groups.has(k.split('.')[0])));
check('Sprache: jeder Schlüssel im Programm ist bekannt', inCode.length > 150 && inCode.every(k => k in de || plural(k)), inCode.filter(k => !(k in de) && !plural(k)).join(', '));
const used = new Set(inHtml.concat(inCode));
check('Sprache: kein Text ohne Verwendung', Object.keys(de).every(k => used.has(k) || used.has(k.replace(/\.(one|other)$/, ''))),
  Object.keys(de).filter(k => !used.has(k) && !used.has(k.replace(/\.(one|other)$/, ''))).join(', '));
check('Sprache: Wahl beim Start', L.pick('en', ['de-DE']) === 'en' && L.pick('de', ['en-US']) === 'de' && L.pick(null, ['en-US', 'de']) === 'de' &&
  L.pick('fr', ['en-GB', 'fr']) === 'en' && L.pick(undefined, undefined) === 'en' && L.pick(null, ['de-AT']) === 'de');
check('Sprache: Platzhalter, Mehrzahl, unbekannter Schlüssel', L.t('shot.title', { nr: 7 }) === 'Schuss 7' && L.tn('msg.loaded', 1) === '1 Schuss geladen.' &&
  L.tn('msg.loaded', 3) === '3 Schüsse geladen.' && L.tn('session.count', 2, { name: 'x' }) === 'x (2 Schüsse)' && L.t('gibt.es.nicht') === 'gibt.es.nicht');

// ---- englische Fassung: Texte und Dezimalpunkt; die Rechnung bleibt dieselbe ----
check('Sprache: umschalten', L.set('en') === 'en' && L.current() === 'en' && L.set('xx') === 'en' && L.locale() === 'en-GB');
check('englisch: Zahlenformat', BT.fmt(1234.56, 1) === '1234.6' && BT.fmt(-0.5, 2) === '−0.50' && BT.fmt(NaN, 1) === '–');
const raEn = BT.analyse(real, {});
check('englisch: Hinweise der Auswertung', /^Channel 1 is at the limit of its range/.test(raEn.reasons.join('|')) && raEn.reasons.length === ra.reasons.length &&
  /^1 sample lost\|2 samples fetched very late/.test(head({ late: 3, late2: 2, verloren: 1 })) && /^1 sample was fetched a little late/.test(note({ late: 1, late2: 0 })),
  raEn.reasons.join('|') + ' / ' + head({ late: 3, late2: 2, verloren: 1 }));
const rowsEn = BT.selftestRows(open), byName = {};
rowsEn.forEach(r => { byName[r.name] = r; });
check('englisch: Selbsttest', rowsEn.length === BT.selftestRows(ev.selftest[0]).length - 1 && byName['Channel 1'].verdict === 'no gauge connected' &&
  byName['Bridge voltage'].verdict === 'about 2.24 V without a gauge' && byName['Bridge voltage'].value === '2.245 V' && byName['Channel 2: noise'].verdict === false &&
  byName['Sampling rate'].value === '31250.4 per s' && byName['Piezo input: baseline'].expected === 'a few mV', JSON.stringify(rowsEn.map(r => r.name)));
check('englisch: Kalibriersprung', BT.calRow(ev.cal[0]).name === 'Calibration step channel 1' && BT.calRow(ev.cal[0]).value === '−1612.9 µV, deviation 0.38 %' &&
  BT.calRow(ev.cal[0]).verdict === true, JSON.stringify(BT.calRow(ev.cal[0])));
ev.notice.length = 0;
dev.write('thr 0.3'); dev.write('pzthr 5000'); dev.write('rate 40'); dev.write('arm'); dev.write('cal 1'); dev.write('disarm');
check('englisch: Antworten des Geräts', ev.notice.length === 4 && /between 5 and 30000 µV/.test(ev.notice[0].text) && /0 \(off\) to 1000 mV are allowed at this gain/.test(ev.notice[1].text) &&
  /Allowed: rate 15, 31 or 62\.$/.test(ev.notice[2].text) && /while the device is armed/.test(ev.notice[3].text), ev.notice.map(n => n.text).join(' | '));
const warned = BT.analyse(Object.assign({}, c, { warning: 'WARNUNG: Aufnahme nicht einwandfrei (Abtastungen verloren, sehr spaet abgeholt oder fehlerhaft) - nicht auswerten' }), {});
check('englisch: Warnung des Geräts an einer Aufnahme', /^The device reports: WARNING: capture not clean/.test(warned.reasons[0]) && warned.reasons.length === 1, warned.reasons.join('|'));
check('englisch: Dateien bleiben, wie sie sind', BT.fileName(7) === 'schuss_007.csv' && BT.sessionTableCsv([]).split(',')[0] === 'schuss' &&
  BT.captureFileText(c.raw, meta) === fileText);
L.set('de');
check('zurück auf Deutsch', BT.fmt(1.5, 1) === '1,5' && /^Kanal 1 steht am Anschlag/.test(BT.analyse(real, {}).reasons[0]) && L.locale() === 'de-DE');

console.log(failed ? failed + ' FEHLER' : 'ALLES OK');
process.exit(failed ? 1 : 0);
