// Offline-first shell: the app opens without a network. API calls always go to
// the network; when they fail, the page keeps the sentence as a draft to finish later.
const CACHE = 'bolo-khata-v24';
const SHELL = ['/app', '/', '/css/app.css', '/css/landing.css', '/js/main.js', '/js/api.js', '/js/i18n.js', '/js/voice.js', '/js/talk.js',
  '/js/screens.js', '/js/customer.js', '/js/settings.js', '/js/landing.js', '/js/login.js', '/js/idle.js', '/js/landing-text.js',
  '/js/lang/hi.js', '/js/lang/en.js', '/js/lang/mr.js', '/js/lang/gu.js', '/js/lang/bn.js', '/js/lang/kn.js', '/icon.svg', '/manifest.webmanifest'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.pathname.startsWith('/api/')) return;
  // Network first (so updates show at once), cache when offline.
  e.respondWith(fetch(e.request).then((res) => {
    if (res.ok && (url.origin === location.origin || url.hostname.endsWith('gstatic.com') || url.hostname.endsWith('googleapis.com'))) {
      const copy = res.clone();
      caches.open(CACHE).then((c) => c.put(e.request, copy));
    }
    return res;
  }).catch(() => caches.match(e.request)));
});
