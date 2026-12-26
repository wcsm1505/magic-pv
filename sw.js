const CACHE = 'magic-pv-f0794705fc';
const FILES = {"./": "8bd05eb7b5fec6d1", "art/foret-avant.webp": "1fa97e22488e5d48", "art/foret-carte.webp": "c2621e5f5762e35e", "art/foret-fond.webp": "5785c8ad35acfe08", "art/foret.jpg": "9812fb8fb779f11e", "art/ile-carte.webp": "01eabd41586ea302", "art/ile-fond.webp": "7079d66cc2570f10", "art/ile.jpg": "2b39418d1baad8d8", "art/mage-fond.jpg": "587cbe39cf32c94e", "art/mage-plan.webp": "710d576fdb42fb04", "art/marais-avant.webp": "42594539daee4c04", "art/marais-carte.webp": "ff38968fd0737010", "art/marais-fond.webp": "bd906fef519b3083", "art/marais.jpg": "01d0fd3ac2ab9723", "art/montagne-avant.webp": "b1569ed1e36a14ec", "art/montagne-carte.webp": "daccc50454802f16", "art/montagne-fond.webp": "749e745ca69a3cdf", "art/montagne.jpg": "a80942c351acdc7c", "art/plaine-carte.webp": "8d8fb4ad407f9d08", "art/plaine-fond.webp": "54fc819abc825048", "art/plaine.jpg": "b7514bcafb725ba9", "art/touches.webp": "f20df1dc4a54c6fe", "fonts/gupter.woff2": "455d1e91edddeeee", "icon-180.png": "2c4876bed982119c", "icon-192.png": "ba939aa054a47dd9", "icon-512.png": "196ec4eaaeb234b2", "manifest.webmanifest": "fe548eb23d57f918", "sons/aureole.mp3": "a4d13a162f39f579", "sons/choisi.mp3": "cfd1f50ddf4cba26", "sons/corde.mp3": "c2c26cf63916d9bf", "sons/coup.mp3": "8fa512e0ac1959cc", "sons/debut.mp3": "c469934a7d283908", "sons/epee.mp3": "a6dfc831b1f23ec6", "sons/glas.mp3": "709d4af29d85ee82", "sons/harpe1.mp3": "92f730a5cc25f36f", "sons/harpe2.mp3": "14c26d34c4d61203", "sons/harpe3.mp3": "555d0b785d5cc131", "sons/harpe4.mp3": "0537eeb88525d9ed", "sons/retour.mp3": "f0d0230676b8c36d", "sons/tic.mp3": "17cc491a5472e471", "sons/trepas.mp3": "8e59faec7222b487", "sons/venin.mp3": "99d2acd219a39618", "voix/accueil.mp3": "055e93c9887224d6", "voix/decor.mp3": "5d59241910ede0ac", "voix/decor2.mp3": "f8726123c4359ebc", "voix/fin.mp3": "fbd77cd968f7becb", "voix/nom1.mp3": "69302119d16faef6", "voix/nom2.mp3": "07a0d8cea7bb11e3", "voix/nom3.mp3": "288e65c968df514e", "voix/nom4.mp3": "1ff9b0cc0dedef8f", "voix/nombre.mp3": "ca161ac248f5585e", "voix/pardon.mp3": "e24b7661b2b0ba6d", "voix/pris.mp3": "4c1f513fc73e6b14", "voix/retour.mp3": "5f59fa9fca26e8ca"}; // fichier -> début de son empreinte SHA-256
const print = async r => [...new Uint8Array(await crypto.subtle.digest('SHA-256', await r.arrayBuffer()))].map(x => x.toString(16).padStart(2, '0')).join('').slice(0, 16);
// Range un fichier : repris d'une version précédente s'il n'a pas changé, sinon téléchargé et vérifié.
async function store(name, download) {
  const cache = await caches.open(CACHE);
  if (await cache.match(name)) return;
  for (const key of await caches.keys()) {
    const old = key.startsWith('magic-pv-') && key !== CACHE && await (await caches.open(key)).match(name);
    if (old && await print(old.clone()) === FILES[name]) { await cache.put(name, old); return; }
  }
  if (!download) return;
  const fresh = await fetch(`${name}?v=${FILES[name]}`, {cache: 'reload'});
  if (!fresh.ok || await print(fresh.clone()) !== FILES[name]) throw new Error(name);
  await cache.put(name, fresh);
}
// La page et ses polices suffisent pour démarrer ; images et sons suivent quand la page le demande.
self.addEventListener('install', e => {
  self.skipWaiting();
  e.waitUntil(Promise.all(Object.keys(FILES).map(name => store(name, !/^(art|sons|voix)\//.test(name)))));
});
let filling = null;
self.addEventListener('message', e => {
  if (e.data === 'complete') e.waitUntil(filling ??= (async () => { for (const name in FILES) await store(name, true).catch(() => {}); filling = null; })());
});
// Supprime les anciennes versions de ce site. Avant la 1.06, la page ne savait pas toujours s'actualiser : on la recharge.
self.addEventListener('activate', e => e.waitUntil((async () => {
  let stuck = false;
  for (const key of await caches.keys()) {
    if (!key.startsWith('magic-pv-') || key === CACHE) continue;
    const page = await (await caches.open(key)).match('./');
    if (page && !(await page.text()).includes('id="fresh"')) stuck = true;
    await caches.delete(key);
  }
  if (stuck) for (const c of await self.clients.matchAll({type: 'window'})) c.navigate(c.url).catch(() => {});
})()));
self.addEventListener('fetch', e => {
  if (e.request.method === 'GET') e.respondWith(caches.match(e.request, {ignoreSearch: true, cacheName: CACHE}).then(hit => hit || caches.match(e.request, {ignoreSearch: true})).then(hit => hit || fetch(e.request)));
});
