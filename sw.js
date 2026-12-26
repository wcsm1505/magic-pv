const CACHE = 'magic-pv-547d03f9a5';
const FILES = ["./", "art/foret-fond.jpg", "art/foret-plans.webp", "art/foret.jpg", "art/ile-fond.jpg", "art/ile-plans.webp", "art/ile.jpg", "art/mage-fond.jpg", "art/mage-plan.webp", "art/marais-fond.jpg", "art/marais-plans.webp", "art/marais.jpg", "art/montagne-fond.jpg", "art/montagne-plans.webp", "art/montagne.jpg", "art/plaine-fond.jpg", "art/plaine-plans.webp", "art/plaine-sol.jpg", "art/plaine.jpg", "fonts/gupter.woff2", "icon-180.png", "icon-192.png", "icon-512.png", "manifest.webmanifest", "voix/accueil.mp3", "voix/decor.mp3", "voix/decor2.mp3", "voix/ecoute.mp3", "voix/fin.mp3", "voix/nom1.mp3", "voix/nom2.mp3", "voix/nom3.mp3", "voix/nom4.mp3", "voix/nombre.mp3", "voix/pardon.mp3", "voix/pris.mp3", "voix/retour.mp3", "voix/terrain0.mp3", "voix/terrain1.mp3", "voix/terrain2.mp3", "voix/terrain3.mp3", "voix/terrain4.mp3"];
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
