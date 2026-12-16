// BullTrace Stand – Oberflaeche: Verbindung zum Geraet, Schussliste, Diagramm, Speichern.
// Die Deutung der Geraeteausgaben und die Auswertung stehen in core.js.
(function () {
  'use strict';
  const $ = id => document.getElementById(id);
  const fmt = BT.fmt;
  // Texte in der eingestellten Sprache (i18n.js). lazy: ein Text, der erst beim Anzeigen gefasst wird und deshalb
  // einem Wechsel der Sprache folgt
  const L = BTLang, t = L.t, tn = L.tn;
  const lazy = (key, params) => () => t(key, params);
  let storedLang = null;
  try { storedLang = localStorage.getItem('bt.lang'); } catch (e) { /* dann nach den Sprachen des Browsers */ }
  L.set(L.pick(storedLang, navigator.languages || [navigator.language]));
  // Farben und Schriften aus style.css; sie aendern sich zur Laufzeit nicht
  const tokens = {};
  const color = name => tokens[name] || (tokens[name] = getComputedStyle(document.documentElement).getPropertyValue(name).trim());
  // Text eines Eingabefelds -> Zahl oder null (Komma und Punkt gelten beide), und zurueck mit dem
  // Dezimaltrennzeichen der Sprache
  const num = text => { const raw = String(text).trim(), v = Number(raw.replace(',', '.')); return raw === '' || !isFinite(v) ? null : v; };
  const txt = v => v === null || v === undefined ? '' : String(v).replace('.', L.decimal());
  const hhmm = d => d.toLocaleTimeString(L.locale(), { hour: '2-digit', minute: '2-digit' });
  const clock = d => d.toLocaleTimeString(L.locale());
  function cell(tr, text, cls) {
    const td = tr.insertCell();
    td.textContent = text;
    if (cls) td.className = cls;
    return td;
  }

  // saved: Nummer des eben gesicherten Schusses, bis wieder scharf geschaltet wird
  const idleDev = () => ({ status: null, armed: false, receiving: false, progress: 0, total: 0, saved: 0 });
  const state = {
    link: null,                       // {kind: 'serial' | 'demo', write(zeile), close()}
    dev: idleDev(),
    session: null,
    selected: -1,                     // Index in session.shots
    dir: null, dirLabel: '',          // Ordner der Sitzung (File System Access), sonst null
    view: { unit: 'uV', range: 'event', k2: true, pz: true, overlay: true },
    cursorPx: null,
    lastStatusAt: 0, linkedAt: 0, pendingCheck: null,
    checks: {}                        // letzter Selbsttest und Kalibriersprung dieser Verbindung
  };

  // ---------------------------------------------------------------- Meldungen
  let noticeTimer = null, noticeMsg = null;
  // text: fertiger Text oder eine Funktion, die ihn liefert (lazy)
  function notify(level, text, sticky) {
    const box = $('notice');
    box.className = 'notice' + (level === 'error' ? ' error' : level === 'good' ? ' good' : '');
    noticeMsg = text;
    $('noticeText').textContent = typeof text === 'function' ? text() : text;
    box.hidden = false;
    clearTimeout(noticeTimer);
    if (!sticky && level !== 'error') noticeTimer = setTimeout(() => { box.hidden = true; }, 7000);
  }
  $('noticeClose').addEventListener('click', () => { $('notice').hidden = true; });

  const logLines = [];
  function log(text) {
    logLines.push(text);
    if (logLines.length > 300) logLines.shift();
    const el = $('log');
    el.textContent = logLines.join('\n');
    el.scrollTop = el.scrollHeight;
  }

  function beep(ok) {
    try {
      const ctx = beep.ctx || (beep.ctx = new (window.AudioContext || window.webkitAudioContext)());
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.frequency.value = ok ? 880 : 300;
      g.gain.setValueAtTime(0.15, ctx.currentTime);
      g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + (ok ? 0.25 : 0.7));
      o.connect(g); g.connect(ctx.destination);
      o.start(); o.stop(ctx.currentTime + (ok ? 0.25 : 0.7));
    } catch (e) { /* ohne Ton geht es auch */ }
  }

  // ---------------------------------------------------------------- Sitzung und Speicher
  // Datenbank des Browsers. "sessions" haelt je Sitzung die Angaben zu den Schuessen, "raw" je Schuss die Zeilen
  // des Geraets (Schluessel [Sitzung, Schussnummer]): eine geaenderte Notiz schreibt so wenige kB statt aller Aufnahmen.
  // "weapons" haelt die Waffen mit ihren Laufmassen, "loads" die Ladungen.
  const store = {
    db: null,
    stored: new WeakSet(),            // Schuesse, deren Zeilen schon in der Datenbank liegen
    names: ['sessions', 'raw', 'weapons', 'loads'],
    open() {
      return new Promise(resolve => {
        try {
          const r = indexedDB.open('bulltrace-stand', 4);
          r.onupgradeneeded = e => {
            if (e.oldVersion < 1) r.result.createObjectStore('sessions', { keyPath: 'id' });
            if (e.oldVersion < 2) {
              const raw = r.result.createObjectStore('raw');
              // Version 1 hielt die Zeilen in der Sitzung selbst: umziehen
              r.transaction.objectStore('sessions').openCursor().onsuccess = ev => {
                const cur = ev.target.result;
                if (!cur) return;
                const s = cur.value;
                s.shots.forEach(shot => { if (shot.raw) raw.put(shot.raw, [s.id, shot.nr]); delete shot.raw; });
                cur.update(s);
                cur.continue();
              };
            }
            if (e.oldVersion < 3) r.result.createObjectStore('weapons', { keyPath: 'id' });
            if (e.oldVersion < 4) r.result.createObjectStore('loads', { keyPath: 'id' });
          };
          r.onsuccess = () => { this.db = r.result; this.db.onversionchange = () => this.db.close(); resolve(true); };
          // blockiert: ein zweites Fenster haelt noch die alte Datenbank offen
          r.onerror = r.onblocked = () => resolve(false);
        } catch (e) { resolve(false); }
      });
    },
    range(id) { return IDBKeyRange.bound([id, -Infinity], [id, Infinity]); },
    // fn(sessions, raw, weapons, loads) stellt die Anfragen; sein Ergebnis gilt, sobald alles gelesen oder geschrieben ist
    tx(mode, fn) {
      if (!this.db) return Promise.resolve(null);
      return new Promise(resolve => {
        try {
          const tx = this.db.transaction(this.names, mode);
          const result = fn(...this.names.map(name => tx.objectStore(name)));
          tx.oncomplete = () => resolve(result);
          tx.onerror = tx.onabort = () => resolve(null);
        } catch (e) { resolve(null); }
      });
    },
    put(s) {
      const fresh = s.shots.filter(shot => !this.stored.has(shot));
      const nrs = new Set(s.shots.map(shot => shot.nr));
      const lean = Object.assign({}, s, { shots: s.shots.map(({ raw, ...rest }) => rest) });
      return this.tx('readwrite', (sessions, raw) => {
        sessions.put(lean);
        raw.getAllKeys(this.range(s.id)).onsuccess = e => {
          e.target.result.forEach(key => { if (!nrs.has(key[1])) raw.delete(key); });     // geloeschte Schuesse
          fresh.forEach(shot => raw.put(shot.raw, [s.id, shot.nr]));
        };
        return true;
      }).then(ok => { if (ok) fresh.forEach(shot => this.stored.add(shot)); return ok; });
    },
    get(id) {
      return this.tx('readonly', (sessions, raw) => {
        const out = {};
        sessions.get(id).onsuccess = e => { out.session = e.target.result; };
        raw.getAllKeys(this.range(id)).onsuccess = e => { out.keys = e.target.result; };
        raw.getAll(this.range(id)).onsuccess = e => { out.lines = e.target.result; };
        return out;
      }).then(out => {
        const s = out && out.session;
        if (!s) return null;
        const byNr = new Map(out.keys.map((key, i) => [key[1], out.lines[i]]));
        s.shots.forEach(shot => { shot.raw = byNr.get(shot.nr) || []; this.stored.add(shot); });
        return s;
      });
    },
    // alles aus einem Bereich: 'sessions' (ohne die Zeilen der Aufnahmen), 'weapons' oder 'loads'
    items(name) {
      return this.tx('readonly', (...stores) => {
        const out = [];
        stores[this.names.indexOf(name)].getAll().onsuccess = e => out.push(...e.target.result);
        return out;
      });
    },
    putItem(name, item) { return this.tx('readwrite', (...stores) => { stores[this.names.indexOf(name)].put(item); return true; }); },
    deleteItem(name, id) { return this.tx('readwrite', (...stores) => { stores[this.names.indexOf(name)].delete(id); return true; }); }
  };

  function pad(n) { return String(n).padStart(2, '0'); }
  // Ortszeit mit Abstand zur Weltzeit, z. B. 2026-11-28T10:15:02+01:00
  function localIso(d) {
    const off = -d.getTimezoneOffset(), a = Math.abs(off);
    return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()) + 'T' + pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' +
      pad(d.getSeconds()) + (off >= 0 ? '+' : '-') + pad(Math.floor(a / 60)) + ':' + pad(a % 60);
  }
  // Die Waffe traegt, was die Auswertung braucht: Laufmasse an den Messstellen, Huelse, k-Faktor. Die Sitzung haelt
  // eine eigene Kopie (session.settings); Aenderungen gehen an beide, damit die naechste Sitzung sie mitbringt.
  let weapons = [];                     // Stand der Datenbank
  // Eingabefeld -> Feld der Waffe
  const WEAPON_FIELDS = {
    inWName: 'name', inWCartridge: 'cartridge', inBore: 'bore_mm', inBarrel: 'barrel_mm',
    inOuter: 'outer_mm', inInner: 'inner_mm', inCaseWall: 'case_wall_mm', inPos: 'pos_mm', inOuter2: 'outer2_mm', inPos2: 'pos2_mm',
    inK: 'k', inE: 'E', inNu: 'nu', inAxial: 'axial', inCaseYield: 'case_yield'
  };
  const WEAPON_TEXT = ['name', 'cartridge'];
  // was bullistics zu einer Waffe weiss: wird dort gepflegt und bei jedem Abruf uebernommen
  const REMOTE_KEYS = ['name', 'cartridge', 'bore_mm', 'barrel_mm'];
  // Eintrag (Waffe, Ladung) zu einer Feldliste {Eingabefeld: Feld}; text nennt die Felder mit Text statt Zahl
  function blank(fields, text) {
    const o = { id: null };
    Object.values(fields).forEach(key => { o[key] = text.includes(key) ? '' : null; });
    return o;
  }
  function fillFields(fields, text, o) {
    for (const id in fields) $(id).value = text.includes(fields[id]) ? o[fields[id]] || '' : txt(o[fields[id]]);
  }
  function readFields(fields, text, base) {
    const o = Object.assign({}, base);
    for (const id in fields) o[fields[id]] = text.includes(fields[id]) ? $(id).value.trim() : num($(id).value);
    return o;
  }
  function blankWeapon() { return Object.assign(blank(WEAPON_FIELDS, WEAPON_TEXT), BT.DEFAULTS); }
  // der aktuelle Stand einer Waffe: aus der Liste, sonst die mitgegebene Kopie einer Sitzung
  function weaponCopy(settings) {
    return Object.assign(blankWeapon(), settings && (weapons.find(w => w.id && w.id === settings.id) || settings));
  }
  function weaponTitle(w) { return [w.name || t('rifle.unnamed'), w.cartridge].filter(Boolean).join(', '); }

  // Ladungen: wie die Waffen eine Liste in der Datenbank. Jeder Schuss traegt eine eigene Kopie (shot.load) und
  // seine Pulvermenge (shot.charge_gr), damit eine Ladeleiter mit einer Ladung auskommt. session.next haelt
  // beides fuer den naechsten Schuss; dort wird es vor dem Schuss eingetragen.
  let loads = [];                       // Stand der Datenbank
  const LOAD_FIELDS = { inLName: 'name', inLPowder: 'powder', inLBullet: 'bullet', inLBulletGr: 'bullet_gr', inLCoal: 'coal_mm', inLCase: 'case' };
  const LOAD_TEXT = ['name', 'powder', 'bullet', 'case'];
  function blankLoad() { return blank(LOAD_FIELDS, LOAD_TEXT); }
  // "Matchladung, 44,0 gr N135, 168 gr SMK"
  function loadTitle(load, charge_gr) {
    const charge = charge_gr === null || charge_gr === undefined ? '' : fmt(charge_gr, 1) + ' gr';
    const weight = load.bullet_gr > 0 ? txt(load.bullet_gr) + ' gr' : '';
    return [load.name, [charge, load.powder].filter(Boolean).join(' '), [weight, load.bullet].filter(Boolean).join(' ')].filter(Boolean).join(', ');
  }
  // was in Liste, Kopf und Datei als Ladung des Schusses steht; shot.label ist der freie Text aelterer Aufnahmen
  function shotTitle(shot) { return loadTitle(shot.load || {}, shot.charge_gr) || shot.label || ''; }
  // kurz fuer die schmale Spalte der Schussliste: Menge und Pulver, sonst die Bezeichnung
  function shotShort(shot) {
    const load = shot.load || {};
    return loadTitle({ powder: load.powder }, shot.charge_gr) || load.name || shotTitle(shot);
  }
  // Ladung und Pulvermenge fuer den naechsten Schuss setzen; schon aufgenommene Schuesse aendert das nicht
  function setNext(load, charge_gr) {
    state.session.next = { load, charge_gr };
    touch();
    renderApply();
  }
  // ... ausser auf ausdruecklichen Wunsch: vor dem Schuss vergessen umzustellen, danach nachtragen
  function renderApply() {
    const shot = currentShot(), next = state.session.next;
    const id = load => (load && load.id) || null, val = v => v === undefined ? null : v;
    $('btnApplyLoad').hidden = !shot || (id(shot.load) === id(next.load) && val(shot.charge_gr) === val(next.charge_gr));
    if (shot) $('btnApplyLoad').textContent = t('form.apply', { nr: shot.nr });
  }

  // from: Waffe der vorigen Sitzung; die neue Sitzung uebernimmt sie
  function newSession(from) {
    const d = new Date();
    const day = d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
    return {
      id: 's' + d.getTime(), version: 1, created: d.toISOString(),
      name: t('session.default', { day }), folder: day + '_' + pad(d.getHours()) + pad(d.getMinutes()),
      settings: weaponCopy(from),
      temp_C: null, next: { load: null, charge_gr: null }, shots: []
    };
  }

  // Schuss -> {capture, a, rev}: die gelesene Aufnahme und ihre Auswertung mit den Einstellungen vom Stand rev
  const cache = new WeakMap();
  let settingsRev = 0;
  // die Zeilen haelt der Schuss selbst (shot.raw), die gelesene Aufnahme braucht sie nicht noch einmal
  function remember(shot, capture) {
    if (capture) capture.raw = null;
    const hit = { capture, a: null, rev: -1 };
    cache.set(shot, hit);
    return hit;
  }
  function analysisOf(shot) {
    const hit = cache.get(shot) || remember(shot, BT.parseCaptureText(shot.raw.join('\n')));
    if (hit.rev !== settingsRev) {
      hit.a = hit.capture ? BT.analyse(hit.capture, state.session.settings) : null;
      hit.rev = settingsRev;
    }
    return hit;
  }

  // Angaben zum Schuss: Feld im Programm -> Name in der Zeile "# stand {...}" der Datei. Was in den Dateien steht,
  // haengt nicht von der Sprache ab: Namen und feste Werte ("sauber", "pruefen", "(Uebung)") bleiben, wie sie
  // sind. Nur die Spalte "hinweise" ist freier Text in der eingestellten Sprache.
  const META_KEYS = { time: 'zeit', label: 'bezeichnung', v0: 'v0_mps', note: 'notiz', demo: 'uebung',
                      load: 'ladung', charge_gr: 'pulver_gr', device: 'geraet', checks: 'pruefung' };
  function shotMeta(shot) {
    const s = state.session.settings, meta = { schuss: shot.nr };
    for (const key in META_KEYS) if (shot[key] !== undefined) meta[META_KEYS[key]] = shot[key];
    meta.bezeichnung = shotTitle(shot);
    return Object.assign(meta, { sitzung: state.session.name, temperatur_C: state.session.temp_C, waffe: s });
  }
  function fromMeta(meta) {
    const out = {};
    for (const key in META_KEYS) if (meta[META_KEYS[key]] !== undefined) out[key] = meta[META_KEYS[key]];
    return out;
  }
  function tableRows() {
    return state.session.shots.map(shot => {
      const { capture, a } = analysisOf(shot), load = shot.load || {};
      return {
        schuss: shot.nr, zeit: shot.time, bezeichnung: shotTitle(shot), v0_mps: shot.v0,
        pulver: load.powder, pulver_gr: shot.charge_gr, geschoss: load.bullet, geschoss_gr: load.bullet_gr,
        patronenlaenge_mm: load.coal_mm, temperatur_C: state.session.temp_C,
        spitze_uV: a && a.k1.clear ? +a.k1.peak.toFixed(1) : null, dehnung_ue: a && isFinite(a.strain_ue) ? +a.strain_ue.toFixed(1) : null,
        druck_bar: a && isFinite(a.pressure_bar) ? +a.pressure_bar.toFixed(0) : null,
        huelse_bar: a && a.caseShare_bar ? +a.caseShare_bar.toFixed(0) : null,
        anstieg_ms: a && a.k1.rise_ms !== null ? +a.k1.rise_ms.toFixed(4) : null, breite_ms: a && a.k1.width_ms !== null ? +a.k1.width_ms.toFixed(4) : null,
        rate_sps: capture ? capture.header.rate_sps : null, bruecke_V: a ? +a.exc_V.toFixed(4) : null,
        guete: a && a.ok ? 'sauber' : 'pruefen', hinweise: a ? a.reasons.concat(a.notes).join('; ') : t('an.unreadable'),
        notiz: [shot.note, shot.demo ? '(Uebung)' : ''].filter(Boolean).join(' '),
        waffe: state.session.settings.id ? weaponTitle(state.session.settings) : '', datei: BT.fileName(shot.nr)
      };
    });
  }

  const dirty = new Set();              // Schuesse, deren Datei neu geschrieben werden muss
  let saveTimer = null, saving = Promise.resolve();
  // jetzt sichern, auch was noch auf die Verzoegerung wartet; liefert, wann alles geschrieben ist
  function flush() {
    clearTimeout(saveTimer);
    saving = saving.then(saveNow).catch(e => log(t('save.failed', { msg: e.message })));
    return saving;
  }
  function touch(shot) {
    if (shot) dirty.add(shot);
    clearTimeout(saveTimer);
    saveTimer = setTimeout(flush, 300);
  }
  // etwas geaendert, das in jeder Schussdatei steht (Name der Sitzung, Einstellungen, neuer Ordner)
  function touchAll() {
    state.session.shots.forEach(shot => dirty.add(shot));
    touch();
  }
  async function writeFile(name, text) {
    const fh = await state.dir.getFileHandle(name, { create: true });
    const w = await fh.createWritable();
    await w.write(text);
    await w.close();
  }
  async function saveNow() {
    const s = state.session;
    const putting = store.put(s);
    try { localStorage.setItem('bt.current', s.id); } catch (e) { /* nur eine Bequemlichkeit */ }
    let inFolder = false, folderError = null;
    if (state.dir) {
      const todo = Array.from(dirty);
      dirty.clear();
      try {
        await Promise.all(todo.map(shot => writeFile(BT.fileName(shot.nr), BT.captureFileText(shot.raw, shotMeta(shot))))
          .concat(writeFile('sitzung.csv', BT.sessionTableCsv(tableRows()))));
        inFolder = true;
      } catch (e) {
        folderError = e;
        todo.forEach(shot => dirty.add(shot));       // beim naechsten Sichern noch einmal versuchen
      }
    }
    const inBrowser = await putting;
    if (folderError) saveInfo = { warn: true, key: 'save.folderFailed', params: { msg: folderError.message } };
    else if (inFolder) saveInfo = { key: 'save.inFolder', params: { dir: state.dirLabel } };
    else if (inBrowser) saveInfo = { key: s.shots.length ? 'save.inBrowser' : 'save.nothing' };
    else saveInfo = { warn: true, key: 'save.none' };
    renderSave();
  }
  // was das letzte Sichern ergeben hat: {key, params, warn}
  let saveInfo = null;
  function renderSave() {
    if (!saveInfo) return;
    $('saveState').className = 'save-state' + (saveInfo.warn ? ' warn' : '');
    $('saveState').textContent = t(saveInfo.key, saveInfo.params);
  }

  function download(name, text, type) {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([text], { type }));
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }

  // ---------------------------------------------------------------- Diagramm
  let chart = null;
  let pzFactor = 1;                     // mV der Piezofolie je Einheit der linken Achse
  const cursorLine = {
    id: 'cursorLine',
    afterDraw(c) {
      if (state.cursorPx === null) return;
      const area = c.chartArea, x = state.cursorPx;
      if (x < area.left || x > area.right) return;
      c.ctx.save();
      c.ctx.strokeStyle = color('--chart-ash');
      c.ctx.lineWidth = 1;
      c.ctx.setLineDash([4, 3]);
      c.ctx.beginPath(); c.ctx.moveTo(x, area.top); c.ctx.lineTo(x, area.bottom); c.ctx.stroke();
      c.ctx.restore();
    }
  };
  // Millimeterpapier: feines Zwischenraster, Tinte, Achsennamen am Kopf
  const paperGrid = {
    id: 'paperGrid',
    beforeDatasetsDraw(c) {
      const area = c.chartArea, ctx = c.ctx;
      ctx.save();
      ctx.strokeStyle = color('--chart-grid-fine');
      ctx.lineWidth = 1;
      ctx.beginPath();
      [[c.scales.x, true], [c.scales.y, false]].forEach(([scale, vertical]) => {
        const ticks = scale.ticks.map(t => t.value);
        if (ticks.length < 2) return;
        const step = ticks[1] - ticks[0];
        const px = Math.abs(scale.getPixelForValue(ticks[1]) - scale.getPixelForValue(ticks[0]));
        const parts = px / 5 >= 7 ? 5 : px / 2 >= 7 ? 2 : 1;      // nie enger als 7 px
        if (parts === 1) return;
        const fine = step / parts;
        for (let v = Math.ceil(scale.min / fine) * fine; v <= scale.max + 1e-9; v += fine) {
          if (Math.abs(Math.round(v / step) * step - v) < fine / 10) continue;   // dort liegt schon eine Hauptlinie
          const p = Math.round(scale.getPixelForValue(v)) + 0.5;
          if (vertical) { ctx.moveTo(p, area.top); ctx.lineTo(p, area.bottom); }
          else { ctx.moveTo(area.left, p); ctx.lineTo(area.right, p); }
        }
      });
      ctx.stroke();
      ctx.restore();
    },
    // die Messkurve in Tinte, die ein wenig ins Papier gelaufen ist
    beforeDatasetDraw(c, args) {
      if (!c.data.datasets[args.index].bleed) return;
      c.ctx.save();
      c.ctx.shadowColor = color('--chart-measured-bleed');
      c.ctx.shadowBlur = 5;
      c.ctx.shadowOffsetY = 0.5;
    },
    afterDatasetDraw(c, args) { if (c.data.datasets[args.index].bleed) c.ctx.restore(); },
    // jede Werteachse heisst an ihrem Kopf, waagerecht und in der Farbe ihrer Kurve
    afterDraw(c) {
      const ctx = c.ctx;
      ctx.save();
      ctx.font = '500 12px ' + color('--bl-mono');
      ctx.textBaseline = 'bottom';
      (c.$caps || []).forEach(cap => {
        ctx.fillStyle = cap.color;
        ctx.textAlign = cap.right ? 'right' : 'left';
        ctx.fillText(cap.text, cap.right ? c.width - 2 : 0, c.chartArea.top - 8);
      });
      ctx.restore();
    }
  };
  // Nachkommastellen, die der Abstand der Teilstriche braucht (500 -> 0; 12,5 -> 1)
  function tickDigits(ticks, factor) {
    const step = ticks.length > 1 ? Math.abs(ticks[1].value - ticks[0].value) * factor : 1;
    for (let d = 0; d < 3; d++) {
      const s = step * Math.pow(10, d);
      if (Math.abs(s - Math.round(s)) < 1e-6) return d;
    }
    return 3;
  }
  // auf 1, 2, 2,5 oder 5 mal eine Zehnerpotenz aufrunden
  function roundUp(x) {
    if (!(x > 0) || !isFinite(x)) return 1;
    const e = Math.pow(10, Math.floor(Math.log10(x))), m = x / e;
    return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * e;
  }
  function buildChart() {
    Chart.defaults.font.family = color('--bl-mono') || 'monospace';
    Chart.defaults.font.size = 12;
    Chart.defaults.color = color('--chart-ash');
    const grid = { color: color('--chart-grid'), tickColor: color('--chart-axis') }, border = { color: color('--chart-axis') };
    const mirrorY = s => { s.min = s.chart.scales.y.min; s.max = s.chart.scales.y.max; };
    const dpr = window.devicePixelRatio || 1;
    chart = new Chart($('chart'), {
      type: 'line',
      data: { datasets: [] },
      options: {
        animation: false, parsing: false, normalized: true, responsive: true, maintainAspectRatio: false,
        // bei 125/150 % Anzeigeskalierung wird die Schrift sonst weich: dann mit mindestens doppelter Aufloesung zeichnen
        devicePixelRatio: Number.isInteger(dpr) ? dpr : Math.max(2, Math.ceil(dpr)),
        layout: { padding: { top: 24 } },
        events: [],
        elements: { point: { radius: 0 }, line: { borderWidth: 1.7, tension: 0 } },
        scales: {
          // includeBounds: false haelt die Teilstriche gleichmaessig; paperGrid und tickDigits rechnen mit dem Abstand der ersten beiden
          x: { type: 'linear', grid, border, title: { display: true, text: t('chart.x'), color: color('--chart-ash') },
               ticks: { callback: (v, i, ticks) => fmt(v, Math.max(1, tickDigits(ticks, 1))), maxRotation: 0, includeBounds: false } },
          y: { type: 'linear', grid, border, ticks: { callback: (v, i, ticks) => fmt(v, tickDigits(ticks, 1)) } },
          // die rechte Achse ist die linke mit anderer Beschriftung (mal pzFactor): die Folie laeuft auf der linken
          // Achse mit, beide Nulllinien liegen deshalb immer aufeinander
          yPz: { type: 'linear', position: 'right', display: false, grid: { drawOnChartArea: false }, border,
                 afterDataLimits: mirrorY,
                 afterBuildTicks(s) { mirrorY(s); s.ticks = s.chart.scales.y.ticks.map(t => ({ value: t.value })); },
                 ticks: { callback: (v, i, ticks) => fmt(v * pzFactor, tickDigits(ticks, pzFactor)) } }
        },
        plugins: { legend: { display: false }, tooltip: { enabled: false } }
      },
      plugins: [paperGrid, cursorLine]
    });

    const cv = $('chart');
    let drag = null;
    cv.addEventListener('mousemove', e => {
      if (drag) {
        const sx = chart.scales.x, span = sx.max - sx.min, dv = (drag.px - e.offsetX) / (sx.right - sx.left) * span;
        setRange(drag.min + dv, drag.max + dv);
        return;
      }
      state.cursorPx = e.offsetX;
      showCursor();
      chart.draw();
    });
    cv.addEventListener('mouseleave', () => { state.cursorPx = null; drag = null; showCursor(); chart.draw(); });
    cv.addEventListener('wheel', e => {
      if (!currentShot()) return;
      e.preventDefault();
      const sx = chart.scales.x, at = sx.getValueForPixel(e.offsetX), f = e.deltaY > 0 ? 1.3 : 1 / 1.3;
      setRange(at - (at - sx.min) * f, at + (sx.max - at) * f);
    }, { passive: false });
    cv.addEventListener('mousedown', e => { if (currentShot()) drag = { px: e.offsetX, min: chart.scales.x.min, max: chart.scales.x.max }; });
    window.addEventListener('mouseup', () => { drag = null; });
    cv.addEventListener('dblclick', () => selectRange('event'));
  }
  // der gewaehlte Zeitausschnitt: 'event', 'wide', 'all' oder 'custom' (mit Mausrad oder Ziehen eingestellt)
  function markRange() {
    document.querySelectorAll('button[data-range]').forEach(b => b.classList.toggle('on', b.dataset.range === state.view.range));
  }
  function setRange(min, max) {
    if (!(max - min > 0.02)) return;                       // nicht enger als 20 µs
    state.view.range = 'custom';
    markRange();
    chart.options.scales.x.min = min; chart.options.scales.x.max = max;
    chart.update('none');
  }
  function selectRange(name) {
    state.view.range = name;
    markRange();
    renderChart();
  }

  function currentShot() { return state.session && state.session.shots[state.selected] || null; }
  function unitOf(a) {
    const u = state.view.unit;
    if (u === 'ue') return { name: 'µε', title: t('chart.ue'), conv: a.toStrain, peak: a.strain_ue };
    if (u === 'bar') return { name: 'bar', title: t('chart.bar'), conv: a.toPressure, peak: a.pressure_bar };
    return { name: 'µV', title: t('chart.uV'), conv: v => v, peak: a.k1.peak };
  }
  // Was vom gewaehlten Schuss gezeichnet wird, in Zeichenreihenfolge (die Messkurve zuletzt, also obenauf).
  // Diagramm und Ablesung am Mauszeiger nehmen beide diese Liste.
  function seriesOf(a) {
    const u = unitOf(a), out = [];
    // die Polung der Folie ist beliebig: der Ausschlag wird nach oben gezeichnet, damit die Form vergleichbar ist
    if (a.pz.connected && state.view.pz) {
      out.push({ name: t(a.pz.sign < 0 ? 'series.pzRev' : 'series.pz'), unit: 'mV', digits: 1, right: true, values: a.pz.signal,
                 conv: v => v * a.pz.sign, line: { borderColor: color('--chart-piezo'), borderWidth: 1.3, borderDash: [6, 4] } });
    }
    if (a.k2.connected && state.view.k2 && state.view.unit !== 'bar') {
      out.push({ name: t('series.k2'), unit: u.name, digits: 0, values: a.k2.signal, conv: u.conv,
                 line: { borderColor: color('--chart-second'), borderWidth: 1.3 } });
    }
    out.push({ name: t('series.k1'), unit: u.name, digits: 0, values: a.k1.signal, conv: u.conv,
               line: { borderColor: color('--chart-measured'), borderWidth: 2, bleed: true } });
    return out;
  }
  // conv(wert, i): der Druck haengt auch von der Abtastung ab (Anteil der Huelse, solange sie anliegt)
  function points(time, y, conv) {
    const out = new Array(time.length);
    for (let i = 0; i < time.length; i++) out[i] = { x: time[i], y: conv(y[i], i) };
    return out;
  }
  function renderChart() {
    const shot = currentShot();
    const a = shot && analysisOf(shot).a;
    $('empty').textContent = t(shot ? 'plot.unreadable' : 'plot.empty');
    $('empty').hidden = !!a;
    $('chart').style.visibility = a ? 'visible' : 'hidden';
    $('showK2').parentElement.hidden = !(a && a.k2.connected);
    $('showPz').parentElement.hidden = !(a && a.pz.connected);
    if (!a) {
      chart.data.datasets = [];
      chart.update('none');
      showCursor();
      return;
    }

    const u = unitOf(a), series = seriesOf(a), pz = series.find(s => s.right);
    // die Folie durch einen runden Faktor geteilt, damit ihr Ausschlag neben dem von Kanal 1 Platz hat
    const k1Amp = a.k1.connected ? Math.abs(u.conv(Math.max(a.k1.max, -a.k1.min))) : 0;
    pzFactor = roundUp(k1Amp > 1e-6 ? Math.abs(a.pz.extreme) / k1Amp : 1);
    const sets = [];
    if (state.view.overlay) {
      state.session.shots.forEach((other, i) => {
        if (i === state.selected || sets.length >= 8) return;
        const o = analysisOf(other).a;
        if (o && o.k1.connected) sets.push({ data: points(o.t_ms, o.k1.signal, unitOf(o).conv), borderColor: color('--chart-measured-faint'), borderWidth: 1, yAxisID: 'y' });
      });
    }
    series.forEach(s => sets.push(Object.assign({ data: points(a.t_ms, s.values, s.right ? v => s.conv(v) / pzFactor : s.conv), yAxisID: 'y' }, s.line)));
    // woraus die Spitze gelesen ist: die Ausgleichskurve durch die Werte um die Spitze und ihr hoechster Punkt
    const fit = a.fitCurve();
    if (fit.t_ms.length) {
      const ink = color('--chart-fit');
      sets.push({ data: fit.t_ms.map((x, j) => ({ x, y: u.conv(fit.uV[j], fit.i) })), borderColor: ink, borderWidth: 1.2, yAxisID: 'y' });
      sets.push({ data: [{ x: fit.tTop_ms, y: u.peak }], showLine: false, pointRadius: 3.5, pointBorderWidth: 1.4,
                  pointBorderColor: ink, pointBackgroundColor: color('--bl-paper-hi'), yAxisID: 'y' });
    }
    chart.data.datasets = sets;

    if (state.view.range !== 'custom') {
      const x = chart.options.scales.x;
      if (state.view.range === 'all') { x.min = a.t_ms[0]; x.max = a.t_ms[a.n - 1]; }
      else if (state.view.range === 'wide') { x.min = -5; x.max = 15; }
      else if (a.k1.clear) { x.min = a.k1.tPeak_ms - 1.5; x.max = a.k1.tPeak_ms + 4.5; }
      else { x.min = -2; x.max = 8; }
    }
    chart.$caps = [{ text: u.title, color: color('--chart-measured') }];
    if (pz) chart.$caps.push({ text: t('chart.inMv', { name: pz.name }), color: color('--chart-piezo'), right: true });
    chart.options.scales.yPz.display = !!pz;
    chart.update('none');
    showCursor();
  }
  function showCursor() {
    const el = $('cursor'), shot = currentShot(), a = shot && analysisOf(shot).a;
    if (!a || state.cursorPx === null) { el.textContent = a ? t('plot.hint') : ''; return; }
    const at = chart.scales.x.getValueForPixel(state.cursorPx);
    let lo = 0, hi = a.n - 1;
    while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (a.t_ms[mid] < at) lo = mid; else hi = mid; }
    const i = at - a.t_ms[lo] < a.t_ms[hi] - at ? lo : hi;
    el.textContent = t('plot.at', { t: fmt(a.t_ms[i], 3) }) +
      seriesOf(a).reverse().map(s => s.name + ' ' + fmt(s.conv(s.values[i], i), s.digits) + ' ' + s.unit).join(', ');
  }

  // ---------------------------------------------------------------- Anzeige
  function metric(label, value, small) {
    return '<div><dt>' + label + '</dt><dd>' + value + (small ? ' <small>' + small + '</small>' : '') + '</dd></div>';
  }
  // Eingabefelder zum gewaehlten Schuss; nur wenn die Auswahl wechselt, sonst wuerde die Eingabe ueberschrieben
  function fillForm() {
    const shot = currentShot();
    $('btnDelete').hidden = !shot;
    $('inV0').disabled = $('inNote').disabled = !shot;
    $('lblNote').textContent = shot ? t('form.noteFor', { nr: shot.nr }) : t('form.note');
    renderLoad();
    $('inCharge').value = txt(state.session.next.charge_gr);
    renderApply();
    $('inV0').value = shot ? txt(shot.v0) : '';
    $('inNote').value = shot ? shot.note || '' : '';
  }
  // Kopf ueber der Kurve: Titel, Kennwerte, Urteil
  function renderReadout() {
    const shot = currentShot();
    const a = shot && analysisOf(shot).a;
    $('shotTitle').textContent = shot ? t('shot.title', { nr: shot.nr }) + (shot.demo ? t('shot.practice') : '') : t('plot.noShot');
    $('shotSub').textContent = shot ? [shotTitle(shot), clock(new Date(shot.time)),
      shot.v0 === null || shot.v0 === undefined ? '' : fmt(shot.v0, 1) + ' m/s'].filter(Boolean).join(', ') : '';

    let html = '';
    if (a && a.k1.clear) {
      const u = unitOf(a), others = [];
      if (state.view.unit !== 'uV') others.push(fmt(a.k1.peak, 0) + ' µV');
      if (state.view.unit !== 'ue') others.push(fmt(a.strain_ue, 0) + ' µε');
      if (state.view.unit !== 'bar' && isFinite(a.pressure_bar)) others.push(fmt(a.pressure_bar, 0) + ' bar');
      if (state.view.unit === 'bar' && a.caseShare_bar) others.push(t('metric.caseShare', { v: fmt(a.caseShare_bar, 0) }));
      html += metric(t('metric.peak'), fmt(u.peak, 0) + ' ' + u.name, others.join(', '));
      html += metric(t('metric.rise'), fmt(a.k1.rise_ms, 3) + ' ms');
      html += metric(t('metric.width'), fmt(a.k1.width_ms, 2) + ' ms');
      if (a.k2.connected && a.k2.clear) html += metric(t('metric.k2Peak'), fmt(a.k2.tPeak_ms - a.k1.tPeak_ms, 2) + ' ms', t('metric.afterK1'));
      if (a.pz.connected) html += metric(t('metric.piezo'), fmt(a.pz.extreme, 0) + ' mV');
    } else if (a) {
      html += metric(t('metric.peak'), '–', t('metric.noSignal'));
    }
    if (a) html += metric(t('metric.noise'), fmt(a.k1.noise, 1) + ' µV', a.k1.clear ? t('metric.snr', { v: fmt(a.k1.peak / a.k1.noise, 0) }) : '');
    $('metrics').innerHTML = html;

    const v = $('verdict');
    v.hidden = !a;
    if (a) {
      v.className = 'verdict' + (a.ok ? '' : ' bad');
      v.textContent = (a.ok ? t('verdict.clean') : t('verdict.check', { reasons: a.reasons.join('. ') })) +
        (a.notes.length ? t('verdict.note', { notes: a.notes.join('. ') }) : '');
    }
  }
  function renderSelected() {
    const shot = currentShot();
    const a = shot && analysisOf(shot).a;
    if (a && state.view.unit === 'bar' && !a.hasPressure) {
      state.view.unit = 'ue'; $('unit').value = 'ue';
      notify('info', lazy('rifle.needDims'));
    }
    renderReadout();
    renderChart();
  }

  function fillRow(tr, shot) {
    const a = analysisOf(shot).a, time = new Date(shot.time), demo = shot.demo ? t('shot.practice') : '';
    tr.textContent = '';
    cell(tr, shot.nr);
    cell(tr, isNaN(time) ? '' : hhmm(time));
    cell(tr, shotShort(shot) + demo).title = shotTitle(shot) + demo;
    cell(tr, shot.v0 === null || shot.v0 === undefined ? '' : fmt(shot.v0, 0), 'num');
    cell(tr, a && a.k1.clear ? fmt(a.k1.peak, 0) : '–', 'num');
    cell(tr, t(a && a.ok ? 'list.clean' : 'list.check'), a && a.ok ? 'mark-ok' : 'mark-bad');
  }
  function renderList() {
    const body = $('listBody');
    body.innerHTML = '';
    const shots = state.session.shots;
    $('listEmpty').hidden = shots.length > 0;
    for (let i = shots.length - 1; i >= 0; i--) {
      const tr = body.insertRow();
      if (i === state.selected) tr.className = 'sel';
      fillRow(tr, shots[i]);
      tr.addEventListener('click', () => select(i));
    }
  }
  function select(i) {
    state.selected = i;
    if (state.view.range === 'custom') state.view.range = 'event';
    markRange();
    renderList();
    fillForm();
    renderSelected();
  }
  // Ladung oder v₀ des gewaehlten Schusses geaendert: Listenzeile und Kopf nachziehen, die Kurve bleibt
  function shotEdited(shot) {
    touch(shot);
    const tr = $('listBody').querySelector('tr.sel');
    if (tr) fillRow(tr, shot);
    renderReadout();
  }

  // Zustand des Geraets, wie ihn die grosse Taste zeigt
  function phase() {
    const d = state.dev;
    return !state.link ? 'offline' : d.receiving ? 'receiving' : d.armed ? 'armed' : d.saved ? 'saved' : 'ready';
  }
  const canArm = ph => ph === 'ready' || ph === 'saved';
  const ARM_TEXT = {
    offline: () => [t('arm.offline'), ''],
    receiving: d => [t('arm.receiving'), d.total ? t('arm.progress', { done: d.progress, total: d.total }) : ''],
    armed: () => [t('arm.armed'), t('arm.armedSub')],
    saved: d => [t('arm.saved', { nr: d.saved }), t('arm.savedSub')],
    ready: () => [t('arm.ready'), t('arm.readySub')]
  };
  function renderDevice() {
    const linked = !!state.link, demo = linked && state.link.kind === 'demo', st = state.dev.status;
    $('lamp').className = 'lamp' + (demo ? ' demo' : linked ? ' on' : '');
    $('connText').textContent = t(demo ? 'conn.demo' : linked ? 'conn.linked' : 'conn.none');
    $('btnConnect').textContent = t(linked ? 'conn.disconnect' : 'conn.connect');
    $('btnConnect').classList.toggle('quiet', linked);      // der Akzent gehoert der einen Hauptaktion
    $('btnDemo').hidden = linked;
    $('facts').hidden = !(linked && st);
    if (st) {
      // ein Feld, in dem gerade jemand tippt, ueberschreibt die regelmaessige Abfrage nicht
      const fill = (id, text) => { if (document.activeElement !== $(id)) $(id).value = text; };
      $('fRate').textContent = (st.versatz === 2 ? '2 × ' : '') + fmt(st.rate_sps / 1000, st.rate_sps % 1000 ? 2 : 1) + ' kSPS';
      $('fVbat').textContent = fmt(st.vbat_V, 2) + ' V';
      $('fThr').textContent = fmt(st.threshold_uV, 0) + ' µV';
      $('fBoard').textContent = st.id || '–';
      fill('selRate', String(BT.rateFor(st.rate_sps).arg));
      $('lblShift').hidden = !st.versatz;                   // Firmware vor 2026-12-16 kennt den Befehl nicht
      fill('selShift', String(st.versatz || 1));
      fill('inThr', fmt(st.threshold_uV, 0));
      fill('inPzThr', txt(st.pzthr_mV));
    }
    const ph = phase(), text = ARM_TEXT[ph](state.dev);
    ['btnSelftest', 'btnCal1', 'btnCal2', 'selRate', 'selShift'].forEach(id => { $(id).disabled = !canArm(ph); });
    ['inThr', 'inPzThr', 'inCmd', 'btnCmd'].forEach(id => { $(id).disabled = !linked; });
    $('btnArm').dataset.phase = ph;
    $('btnArm').disabled = ph === 'offline' || ph === 'receiving';
    $('armMain').textContent = text[0];
    $('armSub').textContent = text[1];
  }

  async function listSessions() {
    const all = (await store.items('sessions')) || [];
    if (!all.some(s => s.id === state.session.id)) all.push(state.session);       // eben begonnen, noch nicht gesichert
    const sel = $('selSessions');
    sel.innerHTML = '';
    all.sort((x, y) => (x.created < y.created ? 1 : -1)).forEach(s => {
      sel.add(new Option(tn('session.count', s.shots.length, { name: s.name }), s.id, false, s.id === state.session.id));
    });
    sel.disabled = all.length < 2;
  }
  function renderLoad() {
    const load = state.session.next.load, sel = $('selLoad');
    const listed = !!load && loads.some(l => l.id === load.id);
    fillFields(LOAD_FIELDS, LOAD_TEXT, load || blankLoad());
    $('btnLoadDelete').hidden = !listed;
    sel.innerHTML = '';
    // keine Ladung, oder eine, die nicht (mehr) in der Liste steht: als eigene Zeile zeigen
    if (!listed) sel.add(new Option(load ? loadTitle(load) || t('load.new') : t('load.none'), '', false, true));
    loads.slice().sort((x, y) => loadTitle(x).localeCompare(loadTitle(y), L.current()))
      .forEach(l => sel.add(new Option(loadTitle(l) || t('load.blank'), l.id, false, listed && l.id === load.id)));
    sel.add(new Option(t('load.add'), '+'));
  }
  function renderWeapon() {
    const s = state.session.settings, sel = $('selWeapon');
    fillFields(WEAPON_FIELDS, WEAPON_TEXT, s);
    for (const id in WEAPON_FIELDS) $(id).readOnly = !!s.bullisticsId && REMOTE_KEYS.includes(WEAPON_FIELDS[id]);
    $('weaponSource').hidden = !s.bullisticsId;
    $('inAxial').placeholder = t('rifle.axialPh', { v: fmt(BT.axialShare(Object.assign({}, s, { axial: null })), 2) });
    $('btnWeaponDelete').hidden = !s.id;
    sel.innerHTML = '';
    if (!s.id) sel.add(new Option(t('rifle.none'), ''));
    weapons.slice().sort((x, y) => weaponTitle(x).localeCompare(weaponTitle(y), L.current()))
      .forEach(w => sel.add(new Option(weaponTitle(w) + (w.outer_mm > w.inner_mm && w.inner_mm > 0 ? '' : t('rifle.noDims')), w.id, false, w.id === s.id)));
    sel.add(new Option(t('rifle.add'), '+'));
    if (BTRemote.available) sel.add(new Option(t('rifle.pullOption'), '@'));
  }
  function keepWeapon(w) {
    weapons = weapons.filter(x => x.id !== w.id).concat(Object.assign({}, w));
    store.putItem('weapons', w);
  }
  // andere Waffe oder geaenderte Masse: alle Schuesse der Sitzung neu rechnen
  function weaponChanged(settings) {
    state.session.settings = settings;
    settingsRev++;
    renderWeapon();
    touchAll(); renderList(); renderSelected();
  }
  // Waffen aus bullistics holen und merken; ohne Internet bleibt es bei den zuletzt geholten. Was bullistics
  // weiss (REMOTE_KEYS), gilt von dort; was am Stand eingetragen ist (Messstellen, Huelse, k-Faktor), bleibt.
  // silent: beim Start, ohne Meldungen.
  async function pullWeapons(silent) {
    let remote;
    try { remote = await BTRemote.weapons(); }
    catch (e) { if (!silent) notify(e.code === 'offline' ? 'info' : 'error', e.text || e.message); return; }
    remote.forEach(r => {
      const id = 'b' + r.bullisticsId, known = weapons.find(w => w.id === id);
      const w = Object.assign(blankWeapon(), known, { id, bullisticsId: r.bullisticsId });
      REMOTE_KEYS.forEach(key => { if (r[key] !== null && r[key] !== '') w[key] = r[key]; });
      if (JSON.stringify(w) !== JSON.stringify(known)) keepWeapon(w);
    });
    // die Waffe der offenen Sitzung nachziehen, wenn sich in bullistics etwas geaendert hat
    const cur = state.session.settings, now = weapons.find(w => w.id === cur.id);
    if (now && REMOTE_KEYS.some(key => now[key] !== cur[key])) {
      const next = Object.assign({}, cur);
      REMOTE_KEYS.forEach(key => { next[key] = now[key]; });
      weaponChanged(next);
    } else renderWeapon();
    if (silent) return;
    if (!remote.length) notify('info', lazy('rifle.noneRemote'));
    else notify('good', () => tn('rifle.pulled', remote.length));
  }
  function openSession(s) {
    state.session = s;
    state.dir = null;
    dirty.clear();
    settingsRev++;
    s.settings = Object.assign(blankWeapon(), s.settings);
    s.next = s.next || { load: null, charge_gr: null };
    $('inTemp').value = txt(s.temp_C);
    // eine Waffe, die diese Datenbank noch nicht kennt (Sitzung von einem anderen Rechner), in die Liste aufnehmen
    if (s.settings.id && !weapons.some(w => w.id === s.settings.id)) keepWeapon(s.settings);
    $('inSession').value = s.name;
    renderWeapon();
    select(s.shots.length - 1);
    touch();
    listSessions();
  }

  // ---------------------------------------------------------------- Geraet
  // defaults: was gilt, wenn die Aufnahme keine eigenen Angaben mitbringt ({time, label, demo})
  function addShot(capture, defaults) {
    const shots = state.session.shots, prev = shots[shots.length - 1];
    const shot = Object.assign({ v0: null, note: '' }, defaults, fromMeta(capture.meta || {}), { nr: (prev ? prev.nr : 0) + 1, raw: capture.raw });
    remember(shot, capture);
    shots.push(shot);
    touch(shot);
    return shot;
  }
  // ein Schuss vom Geraet: Uhrzeit von jetzt, Ladung und Pulvermenge wie zuletzt eingetragen, dazu Schwelle,
  // Platine und die letzte Pruefung, damit sich spaeter nachvollziehen laesst, womit er aufgenommen wurde
  function liveDefaults() {
    const next = state.session.next, st = state.dev.status;
    const d = { time: localIso(new Date()), label: '', charge_gr: next.charge_gr };
    if (next.load) d.load = Object.assign({}, next.load);
    if (st) d.device = { schwelle_uV: st.threshold_uV, piezo_schwelle_mV: st.pzthr_mV, platine: st.id, firmware: st.fw };
    if (Object.keys(state.checks).length) d.checks = JSON.parse(JSON.stringify(state.checks));
    if (state.link && state.link.kind === 'demo') d.demo = true;
    return d;
  }

  const parser = new BT.DeviceParser({
    line(l) { if (!parser.capturing() || l.charAt(0) === '#') log(l); },
    status(st) { state.dev.status = st; state.dev.armed = !!st.armed; state.lastStatusAt = Date.now(); renderDevice(); },
    armed(on, why) {
      state.dev.armed = on;
      if (on) state.dev.saved = 0;
      if (on && why === 'taster') notify('info', lazy('msg.armedButton'));
      renderDevice();
    },
    captureStart(header) { state.dev.receiving = true; state.dev.progress = 0; state.dev.total = header.samples || 0; renderDevice(); },
    captureProgress(n) { state.dev.progress = n; renderDevice(); },
    capture(c) {
      const shot = addShot(c, liveDefaults());
      const a = analysisOf(shot).a;
      state.dev.receiving = false;
      state.dev.saved = shot.nr;
      beep(a && a.ok);
      select(state.session.shots.length - 1);
      renderDevice();
      if (a && !a.ok) notify('error', () => t('msg.checkShot', { nr: shot.nr, reasons: (analysisOf(shot).a || a).reasons.join('. ') }));
      $('inV0').focus();
    },
    selftest(r) { showSelftest(r); },
    cal(r) { showCal(r); },
    ready() {
      // Gleich nach dem Verbinden ist das die Startmeldung vom Einstecken, die das Geraet noch im Puffer hatte:
      // keine Nachricht wert. Spaeter heisst es, dass das Geraet mitten in der Sitzung neu gestartet ist.
      if (Date.now() - state.linkedAt > 2000) notify('info', lazy('msg.restarted'));
      send('status', true);
    },
    notice(n) { notify(n.level, n.text); }
  });
  const splitter = new BT.LineSplitter(l => parser.feed(l));

  function send(cmd, silent) {
    if (!state.link) { if (!silent) notify('error', lazy('msg.noDevice')); return false; }
    log('> ' + cmd);
    try { state.link.write(cmd); } catch (e) { linkLost(lazy('msg.sendFailed', { msg: e.message })); return false; }
    return true;
  }

  function linkUp(link) {
    state.link = link;
    state.dev = idleDev();
    state.checks = {};                // womoeglich eine andere Platine
    state.linkedAt = Date.now();
    splitter.reset();                 // nichts halb Empfangenes aus der vorigen Verbindung weiterdeuten
    parser.reset();
    $('notice').hidden = true;
    renderDevice();
    const started = Date.now();
    setTimeout(() => send('status', true), 400);
    setTimeout(() => { if (state.link === link && state.lastStatusAt < started) send('status', true); }, 2600);
    setTimeout(() => {
      if (state.link === link && state.lastStatusAt < started)
        notify('error', lazy('msg.noAnswer'));
    }, 6000);
  }
  // reason: Meldung fuer einen unerwarteten Abbruch (lazy); ohne reason hat der Nutzer selbst getrennt
  function linkLost(reason) {
    if (!state.link) return;
    const wasArmed = state.dev.armed;
    state.link = null;
    state.dev = idleDev();
    renderDevice();
    if (reason) notify('error', () => reason() + (wasArmed ? t('msg.wasArmed') : ''));
  }

  async function connectSerial(port) {
    await port.open({ baudRate: 115200, bufferSize: 1 << 20 });
    // Steuerleitungen aus, RTS zuerst. Faellt DTR, solange RTS noch gesetzt ist, startet der ESP32 neu: beim Setzen
    // beider zugleich und beim Schliessen mit gesetzten Leitungen (an der Platine ausprobiert, 28.11.2026).
    // Das Oeffnen selbst startet ihn nicht neu.
    try {
      await port.setSignals({ requestToSend: false });
      await port.setSignals({ dataTerminalReady: false });
    } catch (e) { /* manche Treiber kennen das nicht */ }
    const encoder = new TextEncoder();
    const writer = port.writable.getWriter();
    const link = {
      kind: 'serial', closing: false, reader: null,
      write(line) { writer.write(encoder.encode(line + '\n')).catch(e => linkLost(lazy('msg.lostWrite', { msg: e.message }))); },
      async close() {
        link.closing = true;
        try { if (link.reader) await link.reader.cancel(); } catch (e) { /* schon zu */ }
        try { writer.releaseLock(); } catch (e) { /* schon frei */ }
        try { await port.close(); } catch (e) { /* schon zu */ }
      }
    };
    linkUp(link);
    (async () => {
      const decoder = new TextDecoder();
      let ended = false;
      while (port.readable && !link.closing && !ended) {
        const reader = link.reader = port.readable.getReader();
        try {
          for (;;) {
            const { value, done } = await reader.read();
            if (done) { ended = true; break; }
            splitter.push(decoder.decode(value, { stream: true }));
          }
        } catch (e) { log(t('msg.readError', { msg: e.message })); }
        finally { reader.releaseLock(); }
      }
      if (!link.closing && state.link === link) linkLost(lazy('msg.lost'));
    })();
  }

  async function onConnectClick() {
    if (state.link) { const l = state.link; linkLost(); await l.close(); return; }
    if (!('serial' in navigator)) {
      notify('error', lazy('msg.noSerial'));
      return;
    }
    try {
      const port = await navigator.serial.requestPort({ filters: [{ usbVendorId: 0x303A }] });
      await connectSerial(port);
    } catch (e) {
      if (e.name !== 'NotFoundError') notify('error', lazy('msg.connectFailed', { msg: e.message }));
    }
  }
  function startDemo() {
    const demo = new BT.DemoDevice({ seed: Date.now() & 0xffff });
    demo.onData = chunk => splitter.push(chunk);
    linkUp({ kind: 'demo', write: l => demo.write(l), close: async () => demo.close() });
    notify('info', lazy('msg.demo'), true);
  }

  function toggleArm() {
    const ph = phase();
    if (ph === 'armed') send('disarm');
    else if (canArm(ph)) send('arm');
  }

  // ---------------------------------------------------------------- Pruefen
  // row: {name, value, expected, verdict} aus core.js
  function checkRow(row) {
    const tr = $('checkBody').insertRow(), v = row.verdict;
    cell(tr, row.name);
    cell(tr, row.value, 'num');
    cell(tr, row.expected);
    cell(tr, v === true ? t('check.ok') : v === false ? t('check.bad') : v, v === true ? 'mark-ok' : v === false ? 'mark-bad' : '');
  }
  // Was unter "Geraet pruefen" steht: die Antworten des Geraets (rows: {r, cal}) und der Satz darunter (hint, eine
  // Funktion; null = die Erklaerung). Die Zeilen werden daraus neu gefasst, wenn die Sprache wechselt.
  const checkView = { rows: [], hint: null };
  function renderChecks() {
    $('checkBody').innerHTML = '';
    $('checkTable').hidden = !checkView.rows.length;
    checkView.rows.forEach(x => (x.cal ? [BT.calRow(x.r)] : BT.selftestRows(x.r)).forEach(checkRow));
    $('checkHint').textContent = checkView.hint ? checkView.hint() : t('check.hint');
  }
  // label: Schluessel des Namens der Pruefung
  function startCheck(cmd, label) {
    if (!send(cmd)) return;
    checkView.hint = () => t('check.running', { label: t(label) });
    renderChecks();
    clearTimeout(state.pendingCheck);
    state.pendingCheck = setTimeout(() => { checkView.hint = () => t('check.noAnswer', { label: t(label) }); renderChecks(); }, 8000);
  }
  function showSelftest(r) {
    clearTimeout(state.pendingCheck);
    const at = new Date();
    state.checks.selbsttest = Object.assign({ zeit: localIso(at) }, r);
    checkView.rows = [{ r }];
    checkView.hint = () => t('check.selftestDone', { time: clock(at) });
    renderChecks();
  }
  function showCal(r) {
    clearTimeout(state.pendingCheck);
    state.checks['kalibriersprung' + r.kanal] = Object.assign({ zeit: localIso(new Date()) }, r);
    checkView.rows.push({ r, cal: true });
    checkView.hint = lazy(BT.calRow(r).verdict === true ? 'check.calGood' : 'check.calBad');
    renderChecks();
  }

  // ---------------------------------------------------------------- Sprache
  // feste Texte der Seite: data-i18n nennt den Schluessel des Inhalts, data-i18n-<attribut> den eines Attributs
  function applyStatic() {
    document.documentElement.lang = L.current();
    document.querySelectorAll('[data-i18n]').forEach(el => { el.textContent = t(el.dataset.i18n); });
    ['placeholder', 'title', 'aria-label'].forEach(attr => {
      document.querySelectorAll('[data-i18n-' + attr + ']').forEach(el => el.setAttribute(attr, t(el.getAttribute('data-i18n-' + attr))));
    });
    document.querySelectorAll('button[data-lang]').forEach(b => {
      const on = b.dataset.lang === L.current();
      b.classList.toggle('on', on);
      b.setAttribute('aria-pressed', String(on));
    });
  }
  function setLang(lang) {
    if (lang === L.current() || !L.LANGS.includes(lang)) return;
    L.set(lang);
    try { localStorage.setItem('bt.lang', lang); } catch (e) { /* gilt dann bis zum Schliessen */ }
    applyStatic();
    settingsRev++;                    // die Hinweise der Auswertung sind Text: neu fassen
    chart.options.scales.x.title.text = t('chart.x');
    $('inTemp').value = txt(state.session.temp_C);
    renderDevice(); renderWeapon(); renderList(); fillForm(); renderSelected(); renderChecks(); renderSave(); listSessions();
    if (typeof noticeMsg === 'function') $('noticeText').textContent = noticeMsg();
    touch();                          // sitzung.csv traegt die Hinweise in der neuen Sprache
  }
  applyStatic();
  renderChecks();
  document.querySelectorAll('button[data-lang]').forEach(b => b.addEventListener('click', () => setLang(b.dataset.lang)));

  // ---------------------------------------------------------------- Bedienung
  $('btnConnect').addEventListener('click', onConnectClick);
  $('btnDemo').addEventListener('click', startDemo);
  $('btnArm').addEventListener('click', toggleArm);
  document.addEventListener('keydown', e => {
    if (e.code !== 'Space' || e.repeat) return;
    const tag = (e.target.tagName || '').toLowerCase();
    if (tag === 'input' || tag === 'select' || tag === 'textarea' || tag === 'button' || tag === 'summary') return;
    e.preventDefault();
    toggleArm();
  });

  document.querySelectorAll('button[data-range]').forEach(b => b.addEventListener('click', () => selectRange(b.dataset.range)));
  $('unit').addEventListener('change', e => { state.view.unit = e.target.value; renderSelected(); });
  $('showK2').addEventListener('change', e => { state.view.k2 = e.target.checked; renderChart(); });
  $('showPz').addEventListener('change', e => { state.view.pz = e.target.checked; renderChart(); });
  $('showOverlay').addEventListener('change', e => { state.view.overlay = e.target.checked; renderChart(); });

  $('shotForm').addEventListener('submit', e => { e.preventDefault(); document.activeElement.blur(); });
  $('selLoad').addEventListener('change', e => {
    const id = e.target.value, picked = loads.find(l => l.id === id);
    // die Pulvermenge der vorigen Ladung passt zur neuen nicht: leeren
    if (id === '+' || picked) { setNext(Object.assign({}, picked || blankLoad()), null); $('inCharge').value = ''; }
    renderLoad();
    if (id === '+') { $('dLoad').open = true; $('inLPowder').focus(); }
  });
  $('inCharge').addEventListener('input', e => setNext(state.session.next.load, num(e.target.value)));
  $('btnApplyLoad').addEventListener('click', () => {
    const shot = currentShot(), next = state.session.next;
    shot.load = next.load ? Object.assign({}, next.load) : undefined;
    shot.charge_gr = next.charge_gr;
    shotEdited(shot);
    renderApply();
  });
  // ein Feld der Ladung geaendert: gilt fuer die Liste, den naechsten Schuss und alle Schuesse der Sitzung, die
  // mit dieser Ladung aufgenommen sind; die erste Eingabe ohne gewaehlte Ladung legt eine neue an
  function loadFieldChanged() {
    const cur = state.session.next, load = readFields(LOAD_FIELDS, LOAD_TEXT, cur.load || blankLoad());
    if (!load.id) load.id = 'l' + Date.now();
    loads = loads.filter(l => l.id !== load.id).concat(load);
    store.putItem('loads', load);
    state.session.shots.forEach(shot => { if (shot.load && shot.load.id === load.id) { shot.load = Object.assign({}, load); dirty.add(shot); } });
    setNext(Object.assign({}, load), cur.charge_gr);
    renderLoad(); renderList(); renderReadout();
  }
  Object.keys(LOAD_FIELDS).forEach(id => $(id).addEventListener('change', loadFieldChanged));
  $('btnLoadDelete').addEventListener('click', () => {
    const load = state.session.next.load;
    if (!confirm(t('load.confirmDelete', { title: loadTitle(load) || t('load.blank') }))) return;
    loads = loads.filter(l => l.id !== load.id);
    store.deleteItem('loads', load.id);
    setNext(null, state.session.next.charge_gr);
    renderLoad();
  });
  $('inTemp').addEventListener('change', e => { state.session.temp_C = num(e.target.value); touchAll(); });
  $('inV0').addEventListener('input', e => {
    const shot = currentShot();
    if (shot) { shot.v0 = num(e.target.value); shotEdited(shot); }
  });
  $('inNote').addEventListener('input', e => { const shot = currentShot(); if (shot) { shot.note = e.target.value; touch(shot); } });

  // der Name steht in jeder Schussdatei: die Dateien erst neu schreiben, wenn er fertig eingegeben ist
  $('inSession').addEventListener('input', e => { state.session.name = e.target.value; touch(); });
  $('inSession').addEventListener('change', touchAll);
  // ein Feld der Waffe geaendert; die erste Eingabe ohne gewaehlte Waffe legt eine neue an
  function settingChanged() {
    const s = readFields(WEAPON_FIELDS, WEAPON_TEXT, state.session.settings);
    for (const key in BT.DEFAULTS) if (!(s[key] > 0)) s[key] = BT.DEFAULTS[key];
    if (!s.id) s.id = 'w' + Date.now();
    keepWeapon(s);
    weaponChanged(s);
  }
  Object.keys(WEAPON_FIELDS).forEach(id => $(id).addEventListener('change', settingChanged));
  $('selWeapon').addEventListener('change', e => {
    const id = e.target.value;
    if (id === '@') { renderWeapon(); pullWeapons(false); return; }
    weaponChanged(id === '+' ? blankWeapon() : weaponCopy({ id }));
    if (id === '+') { $('dWeapon').open = true; $('inWName').focus(); }
  });
  $('btnWeaponPull').addEventListener('click', () => pullWeapons(false));
  $('btnWeaponDelete').addEventListener('click', () => {
    const s = state.session.settings;
    if (!confirm(t('rifle.confirmDelete', { title: weaponTitle(s) }))) return;
    weapons = weapons.filter(w => w.id !== s.id);
    store.deleteItem('weapons', s.id);
    weaponChanged(blankWeapon());
  });

  $('btnDir').addEventListener('click', async () => {
    if (!window.showDirectoryPicker) {
      notify('error', lazy('msg.noDirPicker'));
      return;
    }
    try {
      const parent = await window.showDirectoryPicker({ mode: 'readwrite' });
      state.dir = await parent.getDirectoryHandle(state.session.folder, { create: true });
      state.dirLabel = parent.name + '/' + state.session.folder;
      touchAll();
    } catch (e) { if (e.name !== 'AbortError') notify('error', lazy('msg.dirFailed', { msg: e.message })); }
  });
  $('btnExport').addEventListener('click', () => {
    const s = state.session;
    download(s.folder + '_sitzung.json', JSON.stringify(Object.assign({ format: 'bulltrace-stand-sitzung' }, s)), 'application/json');
  });
  $('btnNew').addEventListener('click', async () => {
    await flush();
    openSession(newSession(state.session.settings));
    notify('info', lazy('msg.newSession'));
  });
  $('btnDelete').addEventListener('click', () => {
    const shot = currentShot();
    if (!shot || !confirm(t('msg.confirmDeleteShot', { nr: shot.nr }))) return;
    state.session.shots.splice(state.selected, 1);
    dirty.delete(shot);
    touch();
    select(Math.min(state.selected, state.session.shots.length - 1));
  });
  $('selSessions').addEventListener('change', async e => {
    await flush();
    const s = await store.get(e.target.value);
    if (s) openSession(s);
  });
  $('btnImport').addEventListener('click', () => $('fileIn').click());
  $('fileIn').addEventListener('change', async e => {
    let added = 0, bad = [];
    for (const file of Array.from(e.target.files)) {
      const text = await file.text();
      let sessionFile = null;
      try { const j = JSON.parse(text); if (j && j.format === 'bulltrace-stand-sitzung' && Array.isArray(j.shots)) sessionFile = j; } catch (err) { /* keine Sitzungsdatei */ }
      if (sessionFile) { delete sessionFile.format; await flush(); openSession(sessionFile); added += sessionFile.shots.length; continue; }
      const c = BT.parseCaptureText(text);
      if (c) { addShot(c, { time: localIso(new Date(file.lastModified)), label: file.name.replace(/\.[a-z]+$/i, '') }); added++; }
      else bad.push(file.name);
    }
    e.target.value = '';
    if (added) select(state.session.shots.length - 1);
    if (bad.length) notify('error', lazy('msg.unreadable', { files: bad.join(', ') }));
    else if (added) notify('good', () => tn('msg.loaded', added));
  });

  $('btnSelftest').addEventListener('click', () => startCheck('selftest', 'check.selftestName'));
  $('btnCal1').addEventListener('click', () => startCheck('cal 1', 'check.cal1'));
  $('btnCal2').addEventListener('click', () => startCheck('cal 2', 'check.cal2'));
  $('selRate').addEventListener('change', e => send('rate ' + e.target.value));
  $('selShift').addEventListener('change', e => send('versatz ' + e.target.value));
  $('inThr').addEventListener('change', e => {
    const v = num(e.target.value);
    if (v !== null && v >= BT.THR_UV[0] && v <= BT.THR_UV[1]) { send('thr ' + v); return; }
    // nichts senden und den geltenden Wert wieder zeigen; kleine Werte gehoeren meist ins Nachbarfeld
    e.target.value = state.dev.status ? fmt(state.dev.status.threshold_uV, 0) : '';
    notify('error', lazy('msg.thrRange', { min: BT.THR_UV[0], max: BT.THR_UV[1] }));
  });
  $('inPzThr').addEventListener('change', e => { const v = num(e.target.value); if (v !== null) send('pzthr ' + v); });
  $('cmdForm').addEventListener('submit', e => { e.preventDefault(); const v = $('inCmd').value.trim(); if (v && send(v)) $('inCmd').value = ''; });

  if ('serial' in navigator) navigator.serial.addEventListener('disconnect', () => { if (state.link && state.link.kind === 'serial') linkLost(lazy('msg.unplugged')); });
  window.addEventListener('beforeunload', e => { if (state.dev.armed) { e.preventDefault(); e.returnValue = ''; } });
  // alle paar Sekunden den Zustand abfragen – nicht, solange scharf (kein Datenverkehr waehrend der Aufnahme)
  setInterval(() => { if (canArm(phase()) && Date.now() - state.lastStatusAt > 7000) state.link.write('status'); }, 8000);

  // ---------------------------------------------------------------- Start
  (async function start() {
    buildChart();
    const haveStore = await store.open();
    weapons = (await store.items('weapons')) || [];
    loads = (await store.items('loads')) || [];
    let s = null;
    try { const id = localStorage.getItem('bt.current'); if (id && haveStore) s = await store.get(id); } catch (e) { /* neue Sitzung */ }
    const today = new Date().toISOString().slice(0, 10);
    if (!s || (s.created || '').slice(0, 10) !== today && !s.shots.length) s = newSession(s && s.settings);
    openSession(s);
    renderDevice();
    window.BTStand = { state, send, setLang };      // fuer Tests und Fehlersuche in der Browser-Konsole
    if (BTRemote.available) {
      // von einem Server ausgeliefert (bullistics): die Seite fuer den Stand ohne Internet merken, Waffen holen
      $('btnWeaponPull').hidden = false;
      if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(e => log(t('msg.noOffline', { msg: e.message })));
      if (navigator.onLine) pullWeapons(true);
    }
    if (!('serial' in navigator)) notify('error', lazy('msg.noSerialStart'), true);
    else {
      // ein schon einmal freigegebenes Geraet ohne Nachfrage wieder verbinden
      try {
        const ports = (await navigator.serial.getPorts()).filter(p => p.getInfo().usbVendorId === 0x303A);
        if (ports.length === 1) await connectSerial(ports[0]);
      } catch (e) { log(t('msg.noAuto', { msg: e.message })); }
    }
  })();
})();
