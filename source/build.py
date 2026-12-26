"""Génère le site (racine du dépôt) à partir de source/ : python3 source/build.py"""
import hashlib, json, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT.parent
FONTS = ROOT / 'fonts'

html = (ROOT / 'index.html').read_text()
link = re.search(r'<link rel="stylesheet" href="https://fonts\.googleapis[^"]+">\n', html)

# Polices servies par le site lui-même : aucun appel externe, donc hors ligne possible.
(SITE / 'fonts').mkdir(exist_ok=True)
for f in FONTS.iterdir():
    if f.name != 'fonts.css':
        shutil.copy(f, SITE / 'fonts')
for f in ROOT.glob('icon-*.png'):
    shutil.copy(f, SITE)
for folder in ('art', 'sons'):  # copies exactes : un fichier retiré de source/ disparaît aussi du site
    shutil.rmtree(SITE / folder, ignore_errors=True)
    shutil.copytree(ROOT / folder, SITE / folder)
# voix/vosk.js et voix/fr.tar.gz (52 Mo) ne sont pas copiés ni mis en cache ici : la page les charge au premier accueil du mage.
for old in SITE.glob('voix/*.mp3'):
    old.unlink()
shutil.copytree(ROOT / 'voix', SITE / 'voix', dirs_exist_ok=True)

head = '''<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<link rel="apple-touch-icon" href="icon-180.png">
<link rel="icon" href="icon-192.png">
<link rel="manifest" href="manifest.webmanifest">
'''
def swap(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)

html = swap(html, link[0], head)
html = swap(html, '<style>\n', '<style>\n' + (FONTS / 'fonts.css').read_text() + '\n')
# Une fois installée, la page couvre tout l'écran, barre d'état comprise.
html = swap(html, '</style>', '@media(display-mode:standalone){html,body{height:100vh}}\n</style>')
html = swap(html, '    <claude-share></claude-share>\n', '')
html = re.sub(r'<meta name="claude:search"[^>]*>\n', '', html)
html = swap(html, '</body>', '''<script>
if ('serviceWorker' in navigator) {
  const sw = navigator.serviceWorker, button = document.getElementById('fresh');
  let touched = false, own = false;
  addEventListener('pointerdown', () => { touched = true; }, {capture: true, once: true});
  sw.register('sw.js').then(r => {
    const check = () => { if (!document.hidden) r.update().catch(() => {}); };
    check(); document.addEventListener('visibilitychange', check);
  }).catch(() => {});
  sw.ready.then(r => r.active.postMessage('complete')); // range le reste des fichiers, pour jouer hors ligne
  // Nouvelle version : affichée aussitôt au lancement si personne n'a encore touché l'écran, sinon proposée par un bouton.
  sw.addEventListener('controllerchange', () => { if (own) return; own = true; if (!touched && performance.now() < 15000) { location.reload(); return; } button.hidden = false; sw.controller?.postMessage('complete'); });
  button.addEventListener('click', () => location.reload());
}
</script>
</body>''')
(SITE / 'index.html').write_text(html)

(SITE / 'manifest.webmanifest').write_text(json.dumps({
    'name': 'Compteur PV Magic', 'short_name': 'Magic PV', 'lang': 'fr',
    'start_url': './', 'scope': './', 'display': 'standalone', 'orientation': 'portrait',
    'background_color': '#0b0908', 'theme_color': '#0b0908',
    'icons': [{'src': f'icon-{s}.png', 'sizes': f'{s}x{s}', 'type': 'image/png'} for s in (192, 512)],
}, ensure_ascii=False, indent=2))

# Chaque fichier est identifié par son empreinte : une mise à jour ne télécharge que ce qui a changé.
files = sorted([p.name for p in SITE.glob('icon-*.png')] + [f'fonts/{p.name}' for p in SITE.glob('fonts/*.woff2')] + [f'art/{p.name}' for p in SITE.glob('art/*.*')] + [f'{d}/{p.name}' for d in ('voix', 'sons') for p in SITE.glob(f'{d}/*.mp3')] + ['manifest.webmanifest'])
prints = {name: hashlib.sha256((SITE / (name if name != './' else 'index.html')).read_bytes()).hexdigest()[:16] for name in ['./'] + files}
version = hashlib.sha256(json.dumps(prints).encode()).hexdigest()[:10]
(SITE / 'sw.js').write_text('''const CACHE = 'magic-pv-VERSION';
const FILES = PRINTS; // fichier -> début de son empreinte SHA-256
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
  e.waitUntil(Promise.all(Object.keys(FILES).map(name => store(name, !/^(art|sons|voix)\\//.test(name)))));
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
'''.replace('VERSION', version).replace('PRINTS', json.dumps(prints)))
print(version, files)
