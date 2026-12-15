// BullTrace Stand – haelt die Seite ohne Internet startbereit, wenn sie von einem Server kommt (bullistics.net).
// Erst das Netz fragen, damit ein neuer Stand sofort gilt; ohne Netz oder bei einem Fehler die gemerkte Kopie.
// Aufrufe von bullistics (/api/...) laufen hier nicht durch; die Waffen merkt sich die Seite selbst.
'use strict';
const CACHE = 'bulltrace-stand-1';
// alles, was index.html und style.css laden (test/test_core.js prueft die Liste)
const FILES = [
  'index.html', 'style.css', 'i18n.js', 'core.js', 'remote.js', 'app.js',
  'vendor/chart.umd.min.js', 'vendor/paper-grain.svg',
  'vendor/fonts/bricolage-grotesque-latin-standard-normal.woff2',
  'vendor/fonts/dm-sans-latin-standard-normal.woff2',
  'vendor/fonts/jetbrains-mono-latin-wght-normal.woff2'
];
const SCOPE = new URL('.', self.location).pathname;       // der Ordner, in dem diese Datei liegt

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE)
      .then(cache => cache.addAll(FILES.map(f => new Request(f, { cache: 'no-cache' }))))
      .then(() => self.skipWaiting())
  );
});
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));

// vom Server holen (hoechstens 4 s warten) und die Kopie erneuern
async function fresh(key) {
  const stop = new AbortController();
  const timer = setTimeout(() => stop.abort(), 4000);
  try {
    const answer = await fetch(key, { cache: 'no-cache', credentials: 'same-origin', signal: stop.signal });
    if (answer.status >= 500) throw new Error('Server ' + answer.status);
    if (answer.ok) (await caches.open(CACHE)).put(key, answer.clone());
    return answer;
  } finally { clearTimeout(timer); }
}
self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if (event.request.method !== 'GET' || url.origin !== self.location.origin || !url.pathname.startsWith(SCOPE)) return;
  const key = url.origin + (url.pathname === SCOPE ? SCOPE + 'index.html' : url.pathname);
  event.respondWith(fresh(key).catch(async () => (await caches.match(key)) || Response.error()));
});
