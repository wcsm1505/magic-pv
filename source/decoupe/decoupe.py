"""Découpe les peintures de source/art en plans séparés, pour les animations : python3 source/decoupe/decoupe.py
Produit source/art/<terrain>-plans.webp (découpes transparentes), <terrain>-fond.jpg et plans.json (positions)."""
import json, sys
from pathlib import Path
import cv2, numpy as np

ART = Path(__file__).resolve().parent.parent / 'art'
W, H, UP = 633, 846, 1.6
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ART
rng = np.random.default_rng(4)

def load(name):
    img = cv2.imread(str(ART / f'{name}.jpg'))
    img[:, :4] = img[:, 4:5]; img[:, -4:] = img[:, -5:-4]; img[:3] = img[3:4]; img[-3:] = img[-4:-3]  # liseré du scan
    soft = cv2.GaussianBlur(img, (0, 0), 1.15)  # retire la trame d'impression du scan, puis ravive les contours
    img = np.clip(soft.astype(np.float32) * 1.7 - cv2.GaussianBlur(soft, (0, 0), 2.4).astype(np.float32) * .7, 0, 255).astype(np.uint8)
    img = cv2.fastNlMeansDenoisingColored(img, None, 6, 6, 5, 11)
    return cv2.resize(img, None, fx=UP, fy=UP, interpolation=cv2.INTER_LANCZOS4).astype(np.float32) / 255

lum = lambda i: i @ np.array([.15, .55, .30], np.float32)
def smooth(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
blur = lambda x, s: cv2.GaussianBlur(x, (0, 0), s * UP)
def fill(img, hole, s):  # remplit les zones masquées par une moyenne de ce qui les entoure
    keep = 1 - np.clip(hole, 0, 1); out = None
    for k in (s, s * 3, s * 9):
        w = blur(keep, k); v = blur(img * keep[..., None], k) / np.maximum(w, 1e-4)[..., None]; r = np.clip(w * 12, 0, 1)[..., None]
        out = v * r if out is None else out; done = r if out is not None and k == s else done + (1 - done) * r
        if k != s: out = out + v * r * (1 - prev)
        prev = done
    return out / np.maximum(done, 1e-4)
gx, gy = np.meshgrid(np.linspace(0, 1, round(W * UP)), np.linspace(0, 1, round(H * UP)))
def wobble(axis, amp, seed):  # bord irrégulier, pour finir une forme coupée par le bord du tableau
    r = np.random.default_rng(seed); s = sum(np.sin(axis * f + r.uniform(0, 6)) / k for k, f in ((1, 14), (1.6, 37), (2.4, 83), (3.5, 171)))
    return s * amp / 2
def solid(mask):  # bouche les trous d'une forme pleine
    m = (mask > .5).astype(np.uint8); cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    big = [c for c in cs if cv2.contourArea(c) > 1500]; f = np.zeros_like(m); cv2.drawContours(f, big, -1, 1, -1)
    return blur(f.astype(np.float32), .8)
def poly(pts):
    m = np.zeros(gx.shape, np.uint8); cv2.fillPoly(m, [np.int32([(x * (gx.shape[1] - 1), y * (gx.shape[0] - 1)) for x, y in pts])], 1); return m.astype(np.float32)
def cut(img, a, x0, y0, x1, y1):
    h, w = a.shape; s = np.s_[round(y0 * h):round(y1 * h), round(x0 * w):round(x1 * w)]
    return np.dstack([img[s], np.clip(a[s], 0, 1)])
def fade(a, x0=None, x1=None, y0=None, y1=None):
    for v, g in ((x0, gx), (x1, gx), (y0, gy), (y1, gy)):
        if v: a = a * smooth(*v, g)
    return a
def save(name, sprites, back, width=1024):
    x = y = row = 0; place = {}; pad = 6
    items = sorted(sprites.items(), key=lambda kv: -kv[1].shape[0]); spots = []
    for k, s in items:
        h, w = s.shape[:2]
        if x + w + pad > width: x, y, row = 0, y + row + pad, 0
        spots.append((k, s, x, y)); x += w + pad; row = max(row, h)
    tall = y + row; sheet = np.zeros((tall, width, 4), np.float32)
    for k, s, x, y in spots:
        h, w = s.shape[:2]; sheet[y:y + h, x:x + w] = s
        place[k] = [round(v, 5) for v in ((x + .5) / width, (y + .5) / tall, (x + w - .5) / width, (y + h - .5) / tall, w / h)]
    # couleur prolongée sous les zones transparentes, contre les liserés
    a = sheet[..., 3:]; rgb = sheet[..., :3]; near = cv2.GaussianBlur(rgb * a, (0, 0), 3) / np.maximum(cv2.GaussianBlur(a, (0, 0), 3)[..., None], 1e-3)
    sheet[..., :3] = np.where(a > .98, rgb, near * (1 - a) + rgb * a)
    cv2.imwrite(str(OUT / f'{name}-plans.webp'), (np.clip(sheet, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 84])
    cv2.imwrite(str(OUT / f'{name}-fond.jpg'), (np.clip(back, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 86])
    print(name, f'{width}x{tall}', *(round((OUT / f).stat().st_size / 1024) for f in (f'{name}-plans.webp', f'{name}-fond.jpg')), 'Ko', list(place))
    return place

plans = {}
# ----- Forêt : troncs sombres sur brume claire
i = load('foret'); L = lum(i)
back = fill(i, smooth(.38, .28, L) * (gy < .8), 14); B = lum(back)
dark = np.clip((B - L) / np.maximum(B - .07, .08), 0, 1); a = smooth(.5, .8, dark)
trunk = np.float32([.05, .10, .09]); body = i * .8 + trunk * .2
mid = i.copy()
def column(*rows):  # (y, bord gauche, bord droit)
    y, l, rr = zip(*rows); return blur(((gx > np.interp(gy, y, l) + .002 * np.sin(gy * 40)) & (gx < np.interp(gy, y, rr) + .002 * np.sin(gy * 31))).astype(np.float32), .7)
s = {}
s['gauche'] = cut(body, fade(np.maximum(a, column((0, .076, .193), (.5, .068, .196), (.9, .048, .202)) * (gy < .93)), x0=(.03, .06), x1=(.30, .27), y1=(.93, .86)), .02, 0, .30, .93)
s['droite'] = cut(body, fade(np.maximum(a, column((0, .864, .932), (.3, .866, .936), (.8, .868, .952)) * (gy < .9)), x0=(.68, .73), x1=(1, .985), y1=(.90, .84)), .68, 0, 1, .9)
s['fin'] = cut(body, fade(np.maximum(smooth(.42, .7, dark), column((0, .344, .384), (.45, .336, .384), (.8, .326, .380)) * (gy < .83)), x0=(.325, .333), x1=(.398, .392), y1=(.83, .77)), .32, 0, .40, .83)
s['branchu'] = cut(body, fade(np.maximum(a, column((0, .627, .649), (.4, .636, .661), (.6, .641, .676), (.8, .647, .684)) * (gy < .82)), x0=(.54, .57), x1=(.74, .70), y1=(.82, .77)), .54, 0, .74, .82)
yellow = smooth(.42, .6, i[..., 2]) * smooth(.12, .3, i[..., 2] - i[..., 0]) * smooth(.84, .97, i[..., 2] / np.maximum(i[..., 1], .05))
sap = np.maximum(blur(yellow, .5) * 1.4, smooth(.35, .6, dark) * (gx > .435) * (gx < .50))
s['arbuste'] = cut(i, fade(np.clip(sap, 0, 1), x0=(.40, .43), x1=(.64, .62), y0=(.44, .46), y1=(.76, .71)), .40, .44, .64, .76)
g = smooth(.765, .835, gy + np.abs(L - blur(L, 6)) * .35 + wobble(gx * 5, .016, 3)); s['herbe'] = cut(i, g, .515, .75, .845, 1)
gold = s['herbe'].copy(); gold[..., :3] = np.clip(lum(gold[..., :3])[..., None] * np.float32([.30, 1.02, 1.55]) * 1.15, 0, 1)
gh, gw = gold.shape[:2]; vy, vx = np.mgrid[:gh, :gw].astype(np.float32) / np.float32([gh, gw])[:, None, None]  # touffe arrondie aux bords de brins
crown = .10 + .75 * np.abs(vx - .5) ** 1.6 * 1.6 + wobble(vx * 4, .07, 31) + .05 * np.sin(vx * 211) * np.sin(vx * 57)
gold[..., 3] = np.clip(gold[..., 3], 0, 1) * smooth(0, .05, vy - crown) * smooth(0, .10, .47 - np.abs(vx - .5)) * smooth(1, .86, vy)
plans['foret'] = save('foret', s, cv2.resize(blur(back, 3)[:round(.78 * H * UP)], (384, 400), interpolation=cv2.INTER_AREA))

# ----- Marais : arbres noirs, lune, berges
i = load('marais'); L = lum(i)
rough = cv2.morphologyEx((L * 255).astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61))).astype(np.float32) / 255
rough = blur(rough, 12); a = smooth(.34, .66, np.clip((rough - blur(L, .5)) / np.maximum(rough - .06, .1), 0, 1))
back = fill(i, np.maximum(blur(a, 2) * 1.6, smooth(.55, .62, gy) * smooth(.25, .33, np.abs(gx - .52))), 12)
ink = np.minimum(i * .55 + np.float32([.045, .03, .035]) * .45, .30)
low = smooth(.55, .68, gy)
s = {}
ink[(gx < .05) & (gy > .30)] = np.float32([.07, .05, .055]); left = cut(ink, fade(np.maximum(a, column((0, -.1, .046), (.34, -.1, .058), (.42, -.1, .064), (.6, -.1, .067), (.75, -.1, .082)) * (gy > .375 - gx * 1.5)), x1=(.37, .34), y0=(.05, .09), y1=(.74, .68)) * (1 - .9 * smooth(.16, .30, gx) * smooth(.50, .56, gy)), .012, .05, .37, .74)
s['noueux'] = np.hstack([left[:, :round(.045 * W * UP)][:, ::-1], left])
s['tordu'] = cut(ink, fade(a, x0=(.66, .70), x1=(1, .97), y0=(.13, .16), y1=(.74, .68)) * (1 - .9 * low * np.maximum(smooth(.93, .97, gx), smooth(.80, .74, gx))), .66, .13, 1, .74)
s['grand'] = cut(ink, fade(np.maximum(a, 0), x0=(.30, .33), x1=(.50, .47), y1=(.72, .66)) * (1 - low * smooth(.022, .04, np.abs(gx - .385))), .30, 0, .50, .72)
s['mince'] = cut(ink, fade(a, x0=(.52, .55), x1=(.72, .69), y0=(.03, .05), y1=(.70, .64)) * (1 - low * smooth(.022, .04, np.abs(gx - .635))), .52, .03, .72, .70)
b = smooth(.24, .10, L + wobble(gx * 5, .02, 8) - .12 * smooth(.56, .66, gy)) * smooth(.47, .60, gy + wobble(gx * 3, .035, 5)); s['berge'] = cut(ink, fade(b, x0=(.0, .05), x1=(.37, .30), y1=(.735, .69)), 0, .46, .37, .735)
acacia = s['tordu'].copy(); acacia[..., :3] = np.float32([.05, .10, .17])
plans['marais'] = save('marais', s, cv2.resize(blur(back, 2.5)[:round(.70 * H * UP)], (448, 420), interpolation=cv2.INTER_AREA))

# ----- Montagne : falaises, pics, sapins
i = load('montagne'); L = lum(i); sky = i[:, :, 2]
s = {}
near = smooth(.30, .20, blur(L, 1.2))
lp = poly([(0, .385), (.055, .39), (.075, .425), (.12, .435), (.135, .485), (.21, .54), (.28, .592), (.31, .618), (.35, .622), (.375, .675), (.40, .715), (.42, .78), (.45, .84), (.50, .85), (.50, .91), (0, .91)])
rp = poly([(1, .505), (.965, .54), (.93, .595), (.91, .65), (.89, .667), (.855, .677), (.82, .715), (.79, .765), (.765, .815), (.74, .865), (.74, .91), (1, .91)])
inner = lambda p, k: (cv2.erode(p, np.ones((k, k), np.uint8)))
cliffL = solid(np.maximum(lp * near, inner(lp, 25))); cliffR = solid(np.maximum(rp * near, inner(rp, 25)))
G = cut(i, fade(cliffL, x1=(.50, .45)), .008, .392, .50, .905); D = cut(i, fade(cliffR, x0=(.74, .77)), .74, .512, .992, .905)
D = cv2.resize(D, None, fx=G.shape[0] / D.shape[0], fy=G.shape[0] / D.shape[0], interpolation=cv2.INTER_CUBIC)[:G.shape[0]]
o = 90; ramp = np.linspace(0, 1, o, dtype=np.float32)[None, :, None]  # les deux versants se fondent l'un dans l'autre
s['massif'] = np.hstack([D[:, :-o], D[:, -o:] * (1 - ramp) + G[:, :o] * ramp, G[:, o:]])
mh, mw = s['massif'].shape[:2]; my, mx = np.mgrid[:mh, :mw]; s['massif'][..., 3] *= smooth(0, 3, my - 6 - np.abs(mx - D.shape[1] + 30) * .42 - wobble(mx / mw * 3, 9, 5)).astype(np.float32)
rock = np.maximum(smooth(.72, .60, blur(i[..., 2], .8)), smooth(.02, .10, i[..., 0] - i[..., 2] + .05)); hide = np.maximum(cliffL, cliffR)
haze = fill(i, np.maximum(blur(hide, 3) * 1.8, (gy > .86).astype(np.float32)), 16); bare = i * (1 - blur(hide, 1.5)[..., None]) + haze * blur(hide, 1.5)[..., None]
split = [(0, .15), (.32, .15), (.322, .395), (.315, .45), (.30, .50), (.27, .57), (.25, .80), (0, .80)]
A = solid(np.maximum(rock * poly(split) * (gy > .155), poly([(0, .36), (.24, .36), (.30, .45), (.25, .8), (0, .8)])))
A = A * smooth(0, .012, gx - .058 + (gy - .245) * .20 - wobble(gy * 3, .012, 21)); s['picA'] = cut(bare, fade(A, y1=(.76, .56)), 0, .15, .335, .76)
Bp = solid(np.maximum(rock * poly([(.322, .395), (.40, .25), (.52, .25), (.66, .40), (.74, .52), (.80, .66), (.84, .80), (.25, .80), (.27, .57), (.30, .50), (.315, .45)]), poly([(.35, .40), (.46, .32), (.60, .43), (.70, .56), (.80, .8), (.26, .8), (.29, .55)])))
s['picB'] = cut(bare, fade(Bp, y1=(.80, .60)), .25, .26, .84, .80)
firs = np.maximum(smooth(.42, .26, L) * (gy > .765), (gy > .862).astype(np.float32)); s['sapins'] = cut(i, fade(blur(firs, .4), x0=(.43, .51), x1=(.77, .69)), .43, .765, .77, .905)
grad = i[:round(.29 * H * UP), round(.33 * W * UP):round(.41 * W * UP)].mean(1); tail = i[round(.44 * H * UP):round(.48 * H * UP), round(.715 * W * UP):round(.735 * W * UP)].mean((0, 1))
col = cv2.resize(np.vstack([grad, np.linspace(grad[-1], tail, 240)]).astype(np.float32)[:, None], (64, 420), interpolation=cv2.INTER_LINEAR)
plans['montagne'] = save('montagne', s, blur(col, 4))

# ----- Île : terre vue du ciel
i = load('ile'); land = smooth(-.02, .05, blur(i[..., 1] - i[..., 0], 1.0) + .02 * (lum(i) < .16) + .11 * smooth(.30, .16, lum(i)) * smooth(.23, .30, gy))
s = {}
isle = solid(land * (gy > .27) * (gy < .77)); edge = smooth(.0, .02, gx - .035 - wobble(gy * 2, .035, 11)) * smooth(.0, .02, .965 - gx - wobble(gy * 2, .035, 12))
s['ile'] = cut(i, isle * edge, 0, .27, 1, .77)
top = isle * smooth(0, .02, gx - .50 - wobble(gy * 2, .05, 15)) * smooth(0, .02, .93 - gx - wobble(gy * 2, .05, 16)) * smooth(0, .010, .462 - .55 * (gx - .72) ** 2 - gy + .010 * np.sin(gx * 23) + .006 * np.sin(gx * 61)); s['colline'] = cut(i, solid(top), .44, .27, 1, .50)
far = smooth(.02, .06, fill(i, ((gy > .195) & (gy < .24) & (gx > .16) & (gx < .43)).astype(np.float32), 10)[..., 1] - i[..., 1]) * ((gy > .195) & (gy < .24) & (gx > .16) & (gx < .43)); s['ilot'] = cut(i, blur(far, .6), .16, .19, .43, .245)
plans['ile'] = save('ile', s, cv2.resize(blur(i, 6)[:round(.2 * H * UP)], (256, 128), interpolation=cv2.INTER_AREA))

# ----- Plaine : ciel, crête, buissons, sable redressé vu de dessus
i = load('plaine'); L = lum(i); s = {}
bg = blur(cv2.morphologyEx(L, cv2.MORPH_CLOSE, np.ones((1, 1))), 9); bush = smooth(.03, .10, bg - blur(L, .8)) * (gy > .325) * (gy < .43)
s['buissonG'] = cut(i * .9, fade(np.maximum(bush, 0), x0=(0, .03), x1=(.42, .34), y0=(.325, .34), y1=(.42, .395)), 0, .32, .42, .42)
s['buissonD'] = cut(i * .9, fade(np.maximum(bush, 0), x0=(.54, .60), x1=(1, .97), y0=(.325, .345), y1=(.43, .405)), .54, .32, 1, .43)
s['herbe'], s['arbre'] = gold, acacia
h, w = L.shape; hor = .37; src = np.float32([[.5 + (x - .5) * 1, y] for x, y in ((0, 1), (1, 1), (1, .56), (0, .56))]) * [w, h]
z1, z0 = 1 / (1 - hor), 1 / (.56 - hor); wide = 1 * z1; far_ = wide / z0  # même largeur de sol en bas et en haut
src[2, 0], src[3, 0] = (.5 + far_ / 2 ) * w, (.5 - far_ / 2) * w
sand = cv2.warpPerspective(i, cv2.getPerspectiveTransform(src.astype(np.float32), np.float32([[0, 640], [512, 640], [512, 0], [0, 0]])), (512, 640), flags=cv2.INTER_AREA)
sand = lum(cv2.GaussianBlur(sand, (0, 0), 1)); sand = np.clip(.5 + (sand - cv2.GaussianBlur(sand, (0, 0), 50)) * 1.8, 0, 1)
cv2.imwrite(str(OUT / 'plaine-sol.jpg'), (sand * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 85])
plans['plaine'] = save('plaine', s, cv2.resize(blur(i, .6)[:round(.325 * H * UP)], (512, 352), interpolation=cv2.INTER_AREA))
(Path(__file__).parent / 'plans.json').write_text(json.dumps(plans, separators=(',', ':')))
