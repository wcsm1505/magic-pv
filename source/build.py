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
  navigator.serviceWorker.register('sw.js').catch(() => {});
  // Une nouvelle version vient d'être installée au lancement : on l'affiche tout de suite (la partie est enregistrée).
  navigator.serviceWorker.addEventListener('controllerchange', () => { if (performance.now() < 8000 && !document.querySelector('#mage-back:not([hidden]), #replies.count')) location.reload(); });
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

# La version change avec le contenu : le téléphone recharge alors le cache.
files = sorted([p.name for p in SITE.glob('icon-*.png')] + [f'fonts/{p.name}' for p in SITE.glob('fonts/*.woff2')] + [f'art/{p.name}' for p in SITE.glob('art/*.*')] + [f'{d}/{p.name}' for d in ('voix', 'sons') for p in SITE.glob(f'{d}/*.mp3')] + ['manifest.webmanifest'])
version = hashlib.sha256(b''.join((SITE / f).read_bytes() for f in ['index.html'] + files)).hexdigest()[:10]
(SITE / 'sw.js').write_text(f'''const CACHE = 'magic-pv-{version}';
const FILES = {json.dumps(['./'] + files)};
self.addEventListener('install', e => {{
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES.map(f => new Request(f, {{cache: 'reload'}})))));
}});
// Ne supprime que les anciennes versions de ce site.
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(keys =>
  Promise.all(keys.filter(k => k.startsWith('magic-pv-') && k !== CACHE).map(k => caches.delete(k))))));
self.addEventListener('fetch', e => {{
  if (e.request.method === 'GET') e.respondWith(caches.match(e.request, {{ignoreSearch: true}}).then(hit => hit || fetch(e.request)));
}});
''')
print(version, files)
