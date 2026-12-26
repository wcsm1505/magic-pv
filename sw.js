const CACHE = 'magic-pv-ee2a985ac2';
const FILES = ["./", "art/foret-avant.webp", "art/foret-carte.webp", "art/foret-fond.webp", "art/foret.jpg", "art/ile-carte.webp", "art/ile-fond.webp", "art/ile.jpg", "art/mage-fond.jpg", "art/mage-plan.webp", "art/marais-avant.webp", "art/marais-carte.webp", "art/marais-fond.webp", "art/marais.jpg", "art/montagne-avant.webp", "art/montagne-carte.webp", "art/montagne-fond.webp", "art/montagne.jpg", "art/plaine-carte.webp", "art/plaine-fond.webp", "art/plaine.jpg", "art/touches.webp", "fonts/gupter.woff2", "icon-180.png", "icon-192.png", "icon-512.png", "manifest.webmanifest", "sons/ange1.mp3", "sons/ange2.mp3", "sons/ange3.mp3", "sons/ange4.mp3", "sons/aureole.mp3", "sons/choisi.mp3", "sons/corde.mp3", "sons/coup.mp3", "sons/debut.mp3", "sons/epee.mp3", "sons/glas.mp3", "sons/harpe1.mp3", "sons/harpe2.mp3", "sons/harpe3.mp3", "sons/harpe4.mp3", "sons/mort1.mp3", "sons/mort2.mp3", "sons/mort3.mp3", "sons/mort4.mp3", "sons/mort5.mp3", "sons/retour.mp3", "sons/tic.mp3", "sons/trepas.mp3", "sons/venin.mp3", "voix/accueil.mp3", "voix/decor.mp3", "voix/decor2.mp3", "voix/fin.mp3", "voix/nom1.mp3", "voix/nom2.mp3", "voix/nom3.mp3", "voix/nom4.mp3", "voix/nombre.mp3", "voix/pardon.mp3", "voix/pris.mp3", "voix/retour.mp3"];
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
