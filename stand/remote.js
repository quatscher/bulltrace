// BullTrace Stand – Zugriff auf bullistics. Nur wenn die Seite von bullistics selbst ausgeliefert wird
// (gleiche Adresse): dann gilt die Anmeldung des Browsers dort. Von der Festplatte geoeffnet gibt es keinen Zugriff.
// Benutzt werden: POST /api/auth/refresh (Sitzungs-Cookie -> kurzlebiger Schluessel),
// GET /api/weapon/page (Waffen), GET /api/caliber/{id} (Geschossdurchmesser der Patrone).
(function () {
  'use strict';
  let token = null, tokenUntil = 0;

  function problem(text, code) {
    const e = new Error(text);
    e.code = code;
    return e;
  }
  async function ask(path, options) {
    try { return await fetch(path, options); }
    catch (e) { throw problem('bullistics ist nicht erreichbar. Ohne Internet gelten die zuletzt geholten Waffen.', 'offline'); }
  }
  async function refresh() {
    const r = await ask('/api/auth/refresh', { method: 'POST', credentials: 'same-origin' });
    if (r.status === 401 || r.status === 403) throw problem('Du bist bei bullistics nicht angemeldet. Melde dich dort an und hole die Waffen noch einmal.', 'login');
    if (!r.ok) throw problem('bullistics antwortet mit Fehler ' + r.status + '.', 'server');
    const j = await r.json();
    token = j.token;
    tokenUntil = Date.now() + (j.expiresIn - 30) * 1000;
  }
  async function get(path) {
    if (!token || Date.now() > tokenUntil) await refresh();
    const call = () => ask(path, { headers: { Authorization: 'Bearer ' + token, Accept: 'application/json' } });
    let r = await call();
    if (r.status === 401) { await refresh(); r = await call(); }      // Schluessel abgelaufen
    if (!r.ok) throw problem('bullistics antwortet mit Fehler ' + r.status + '.', 'server');
    return r.json();
  }
  // Meter -> mm, auf ein Tausendstel
  const mm = m => m > 0 ? Math.round(m * 1e6) / 1e3 : null;

  window.BTRemote = {
    available: location.protocol !== 'file:',
    // die eigenen Waffen: [{bullisticsId, name, cartridge, bore_mm, barrel_mm}]
    async weapons() {
      const page = await get('/api/weapon/page?page=0&size=200&sort=name,asc');
      const own = (page.content || []).filter(w => w.ownedByCurrentUser);
      const calibers = {};
      await Promise.all(Array.from(new Set(own.map(w => w.caliberId).filter(Boolean))).map(async id => {
        calibers[id] = await get('/api/caliber/' + id).catch(() => null);
      }));
      return own.map(w => {
        const maker = w.manufacturer || '', name = w.name || '';
        return {
          bullisticsId: w.id,
          name: maker && !name.toLowerCase().includes(maker.toLowerCase()) ? maker + ' ' + name : name,
          cartridge: w.caliberName || '',
          bore_mm: mm(calibers[w.caliberId] && calibers[w.caliberId].bulletDiameterM),
          barrel_mm: mm(w.barrelLength)
        };
      });
    }
  };
})();
