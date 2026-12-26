const CACHE = 'magic-pv-fcbc38a5f7';
const FILES = ["./", "art/foret-fond.jpg", "art/foret-plans.webp", "art/foret.jpg", "art/ile-fond.jpg", "art/ile-plans.webp", "art/ile.jpg", "art/marais-fond.jpg", "art/marais-plans.webp", "art/marais.jpg", "art/montagne-fond.jpg", "art/montagne-plans.webp", "art/montagne.jpg", "art/plaine-fond.jpg", "art/plaine-plans.webp", "art/plaine-sol.jpg", "art/plaine.jpg", "fonts/gupter.woff2", "icon-180.png", "icon-192.png", "icon-512.png", "manifest.webmanifest"];
self.addEventListener('install', e => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES.map(f => new Request(f, {cache: 'reload'})))));
});
// Ne supprime que les anciennes versions de ce site.
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(keys =>
  Promise.all(keys.filter(k => k.startsWith('magic-pv-') && k !== CACHE).map(k => caches.delete(k))))));
self.addEventListener('fetch', e => {
  if (e.request.method === 'GET') e.respondWith(caches.match(e.request, {ignoreSearch: true}).then(hit => hit || fetch(e.request)));
});
