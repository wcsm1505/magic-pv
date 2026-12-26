"""Produit les bruitages de source/sons/ : python3 source/decoupe/sons.py <dossier des voix Piper> <dossier des notes>
Demande numpy, scipy, soundfile, sherpa-onnx==1.12.40 et ffmpeg.
Notes : instruments enregistrés de la banque FluidR3 GM (Frank Wen, CC BY 3.0), un mp3 par note, tirés de github.com/gleitz/midi-js-soundfonts.
Voix : Piper, UPMC Pierre (CC BY-SA 4.0) pour la Mort et SIWIS (CC BY 4.0) pour l'ange."""
import subprocess, sys
from pathlib import Path
import numpy as np, sherpa_onnx as so, soundfile as sf
from scipy.signal import butter, fftconvolve, istft, resample_poly, sosfilt, stft

VOICES, NOTES = Path(sys.argv[1]), Path(sys.argv[2])
OUT = Path(__file__).resolve().parent.parent / 'sons'; OUT.mkdir(exist_ok=True)
SR = 44100
rng = np.random.default_rng(7)

def band(x, lo=None, hi=None, order=2):
    if lo: x = sosfilt(butter(order, lo, 'high', fs=SR, output='sos'), x)
    if hi: x = sosfilt(butter(order, hi, 'low', fs=SR, output='sos'), x)
    return x
def pitch(x, ratio, tempo=1., lower=1.):  # change hauteur et timbre (ratio), la durée (tempo), puis la hauteur seule (lower)
    f = f'asetrate={round(SR * ratio)},aresample={SR},atempo={max(.5, min(2, tempo / ratio)):.4f}' + (f',rubberband=pitch={lower}:formant=preserved:transients=smooth' if lower != 1 else '')
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f, '-f', 'f32le', '-'], input=x.astype('<f4').tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, '<f4').astype(np.float64)
def mix(seconds, *parts):  # (début, volume, son)
    y = np.zeros(int(seconds * SR))
    for at, v, x in parts:
        k = int(at * SR); n = min(len(x), len(y) - k)
        if n > 0: y[k:k + n] += v * x[:n]
    return y
def unit(x): return x / max(1e-9, np.abs(x).max())
def note(kind, name, seconds=3, ratio=1., fade=.4):
    x, sr = sf.read(NOTES / kind / f'{name}.mp3'); x = x.mean(1); x = x[np.argmax(np.abs(x) > .02 * np.abs(x).max()):]
    if ratio != 1: x = np.interp(np.arange(0, len(x) - 1, ratio), np.arange(len(x)), x)
    x = x[:int(seconds * SR)].copy(); k = min(len(x), int(fade * SR)); x[-k:] *= np.linspace(1, 0, k) ** 2
    return unit(x)
def hall(x, seconds, wet, lo=200, hi=4000, gap=.02):  # cathédrale : réflexions au hasard qui s'éteignent
    n = int(seconds * SR); t = np.arange(n) / SR
    r = band(rng.normal(0, 1, n) * 10 ** (-3 * t / seconds) * (t > gap), lo, hi); r /= np.sqrt((r ** 2).sum())
    return x + wet * fftconvolve(x, r)[:len(x)]
def swell(x, a): k = int(a * SR); x = x.copy(); x[:k] *= np.sin(np.linspace(0, np.pi / 2, k)) ** 2; return x
def breath(x):  # la même voix, chuchotée : son spectre porté par du souffle
    f, t, Z = stft(x, SR, nperseg=1024, noverlap=768)
    m = np.abs(Z); m = np.apply_along_axis(lambda c: np.convolve(c, np.ones(9) / 9, 'same'), 0, m)
    return unit(istft(m * np.exp(2j * np.pi * rng.random(Z.shape)), SR, nperseg=1024, noverlap=768)[1])
def save(name, y, tail=.25, drive=1.2, peak=.9):
    k = int(tail * SR); y = y.copy(); y[-k:] *= np.linspace(1, 0, k) ** 2
    y = np.tanh(unit(y) * drive) / np.tanh(drive) * peak
    sf.write(OUT / f'{name}.mp3', y.astype(np.float32), SR, format='MP3', subtype='MPEG_LAYER_III', compression_level=.4)
    spec = np.abs(np.fft.rfft(y)) ** 2; fr = np.fft.rfftfreq(len(y), 1 / SR)
    phone = band(y, 300, None, 4); loud = max(np.sqrt((phone[k:k + 8820] ** 2).mean()) for k in range(0, max(1, len(y) - 8820), 2205))  # ce qu'un petit haut-parleur restitue
    print(f'{name:9s} {20 * np.log10(loud):.0f} dB au téléphone, {len(y) / SR:.2f} s, {(OUT / f"{name}.mp3").stat().st_size // 1024} Ko, énergie : <150 Hz {spec[fr < 150].sum() / spec.sum():.0%}, 150-600 {spec[(fr >= 150) & (fr < 600)].sum() / spec.sum():.0%}, >600 {spec[fr >= 600].sum() / spec.sum():.0%}')

def voice(folder, sid=0, **kw):
    d = VOICES / folder
    tts = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(vits=so.OfflineTtsVitsModelConfig(model=str(next(d.glob('*.onnx'))), tokens=str(d / 'tokens.txt'), data_dir=str(d / 'espeak-ng-data'), **kw), num_threads=2)))
    def speak(text, speed):
        a = tts.generate(text, sid=sid, speed=speed); x = np.array(a.samples, np.float64); g = np.gcd(SR, a.sample_rate); x = resample_poly(x, SR // g, a.sample_rate // g)
        loud = np.where(np.abs(x) > .02 * np.abs(x).max())[0]; return unit(x[max(0, loud[0] - 300):loud[-1] + 1500])
    return speak
man, woman = voice('vits-piper-fr_FR-upmc-medium', 1, noise_scale=.45), voice('vits-piper-fr_FR-siwis-medium', noise_scale=.5)

# La Mort : une voix d'homme abaissée de 134 à 79 Hz, doublée à l'octave et d'un râle. Son timbre baisse moins que sa
# hauteur : au-delà, les mots deviennent incompréhensibles (réglages choisis avec un moteur de reconnaissance vocale).
def reaper(text, seconds):
    x = man(text, 1.); body, deep, rasp = pitch(x, .84, .9, .70), pitch(x, .50, .9), breath(pitch(x, .84, .9))
    y = mix(seconds, (0, 1, unit(body)), (0, .5, band(unit(deep), None, 320)), (0, .3, unit(band(rasp, 900, 7000))))
    y += .9 * band(y, 900, 4500)  # présence : les consonnes
    return hall(np.tanh(band(unit(y), 45) * 1.2), 1.1, .16, 90, 2200, .03)
low = lambda f0, f1, d: (lambda t: np.sin(2 * np.pi * (f1 * t + (f0 - f1) * d / 5 * (1 - np.exp(-5 * t / d)))) * np.exp(-4.5 * t / d))(np.arange(int(d * SR)) / SR)
for k, text in enumerate(['Souffre, mortel.', 'Je prends ton sang.', 'À genoux, mortel.', 'Bientôt, la mort.', 'Ton âme est à moi.']): save(f'mort{k + 1}', reaper(text, 1.6), .35, 1.4)
# Coup : grand tambour de guerre, entendu à chaque point perdu.
drum = lambda: mix(.55, (0, 1, note('taiko_drum', 'C2', .5, .8)), (0, .6, low(190, 60, .4)), (0, .5, note('timpani', 'D3', .5)), (0, .9, band(np.tanh(4 * note('taiko_drum', 'C3', .5)), 220, 2500)), (0, .4, band(rng.normal(0, 1, int(.05 * SR)) * np.linspace(1, 0, int(.05 * SR)) ** 3, 300, 3000)))
save('coup', hall(drum(), .5, .25, 150, 3000), drive=3)
toll = lambda f: note('tubular_bells', 'C3', 3, f, 1)
save('glas', mix(2.6, (0, .5, toll(.55)), (0, .8, hall(drum(), .8, .3)), (.30, 1.4, unit(reaper('Ton heure est venue.', 2.2)))), .7, 1.5)
save('trepas', mix(3.2, (0, .55, toll(.5)), (0, .8, hall(drum(), .8, .3)), (.40, 1.4, unit(reaper('La mort t’emporte.', 2.2))), (1.9, .6, toll(.5))), .9, 1.5)

# L'ange : voix de femme douce, à moitié soufflée, portée par un chœur et une harpe, dans une longue résonance.
def angel(text, seconds):
    x = pitch(woman(text, .9), 1.04, .95)
    y = mix(seconds, (.10, 1, x), (.10, .15, band(breath(x), 1500, 9000)), (.13, .12, pitch(x, 1.557, .95)[:len(x)]))
    return hall(band(y, 180), 1.9, .30, 400, 7000, .035)
choir = lambda names, s: sum(swell(note('choir_aahs', n, s, 1, s * .55), .14) for n in names)
harp = lambda names, gap: [(k * gap, .5, note('orchestral_harp', n, 1.6, 1, 1)) for k, n in enumerate(names)]
for k, (text, notes) in enumerate({'Respire, mon enfant.': 'D4 A4 D5', 'La paix est avec toi.': 'G4 B4 D5', 'La lumière te protège.': 'D4 Gb4 A4', 'Que la lumière te guérisse.': 'A4 D5 E5'}.items()):
    save(f'ange{k + 1}', mix(2.2, (0, 1, unit(angel(text, 2.2))), (0, .20, unit(choir(notes.split(), 2.1)))), .7)
for k, notes in enumerate(['D5 A5', 'E5 B5', 'Gb5 Db6', 'A5 E6']):  # une hauteur par joueur
    save(f'harpe{k + 1}', hall(mix(.9, *harp(notes.split(), .06)), 1.2, .4, 500, 8000), .4, .8, .62)
save('aureole', mix(2.6, (0, 1, unit(hall(mix(2.6, *harp('D4 Gb4 A4 D5 Gb5 A5 D6'.split(), .065)), 1.8, .5, 500, 8000))), (0, .35, unit(choir('D4 A4 D5 Gb5'.split(), 2.5))), (.45, 1.1, unit(angel('Sois béni, mon enfant.', 2.1)))), .9)

# Table : luth, bois, cor, cloche et fer.
lute = lambda n, s=.9: note('acoustic_guitar_nylon', n, s, 1, s * .7)
save('tic', mix(.09, (0, 1, note('woodblock', 'C5', .09, 1, .05)), (0, .5, lute('D5', .09))), .03, 1.6)
save('corde', hall(mix(.4, (0, 1, lute('D4', .4))), .4, .15), .2, .9, .6)
save('retour', hall(mix(.7, (0, 1, lute('A4', .5)), (.09, 1, lute('E4', .5)), (.18, 1, lute('D4', .6))), .5, .2), .3, .9, .6)
horn = lambda n, s: .8 * note('french_horn', n, s, 1, s * .35) + .35 * note('trombone', n, s, 1, s * .35)
save('choisi', hall(mix(2.2, (0, .8, horn('D4', .35)), (.17, .8, horn('A4', .35)), (.34, 1, horn('D5', 1.5)), (.34, .6, horn('A4', 1.5)), (.34, .5, horn('D4', 1.5)), (.34, .55, note('tubular_bells', 'D4', 1.8)), (.34, .6, drum())), 1.6, .4), .8)
march = 'D4 D4 A4 G4 A4 C5 D5'.split(); beat = [0, .24, .36, .72, .84, .96, 1.2]
save('debut', hall(mix(2.9, *[(b, .9, horn(n, .9 if k == 6 else .3)) for k, (n, b) in enumerate(zip(march, beat))], (1.2, .6, horn('A4', 1.2)), (1.2, .5, horn('D4', 1.2)),
     *[(b, .5, lute(n, .8)) for n, b in zip('D3 A3 D4 A3 D3 A3 D4'.split(), beat)], *[(b, .5, drum()) for b in (0, .72, 1.2)], (1.2, .4, note('tubular_bells', 'D4', 1.6))), 1.6, .4), 1)
t = np.arange(int(1.1 * SR)) / SR
steel = sum(np.sin(2 * np.pi * f * t * (1 - .0015 * t) + k) * np.exp(-t * (3.2 + k * .9)) / (1 + k * .35) for k, f in enumerate((417, 1093, 1741, 2489, 3307, 4259, 5381)))
save('epee', hall(mix(1.1, (0, .8, unit(steel)), (0, .5, band(rng.normal(0, 1, int(.06 * SR)) * np.linspace(1, 0, int(.06 * SR)) ** 2, 2500)), (0, .35, drum())), .7, .3), .4, 1.7)
hissing = breath(pitch(man('Du poison.', 1.), .8)); save('venin', hall(mix(1.1, (0, 1, band(hissing, 300, 8000)), (0, .5, unit(reaper('Du poison.', 1.1))), (0, .35, note('cello', 'Db2', .9))), 1, .4), .4, 1.5)
print('total', sum(p.stat().st_size for p in OUT.glob('*.mp3')) // 1024, 'Ko')
