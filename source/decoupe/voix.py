"""Enregistre les répliques du mage dans source/voix/ : python3 source/decoupe/voix.py <dossier vits-piper-fr_FR-upmc-medium>
Demande numpy, scipy, soundfile et sherpa-onnx==1.12.40. Voix : données UPMC Pierre (CC BY-SA 4.0), modèle Piper."""
import sys
from pathlib import Path
import numpy as np, sherpa_onnx as so, soundfile as sf
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

OUT = Path(__file__).resolve().parent.parent / 'voix'
LINES = {
    'accueil': 'Bienvenue, voyageurs. Je suis Barrin, maître des sorciers. Dites-moi, combien de joueurs êtes-vous ?',
    'nombre': 'Combien de joueurs êtes-vous ?',
    'nom1': 'Joueur numéro un, quel est votre nom ?',
    'nom2': 'Joueur numéro deux, quel est votre nom ?',
    'nom3': 'Joueur numéro trois, quel est votre nom ?',
    'nom4': 'Joueur numéro quatre, quel est votre nom ?',
    'decor': 'Et quel est votre environnement ? La montagne, l’île, la forêt, le marais, ou la plaine ?',
    'decor2': 'Et quel est votre environnement ?',
    'terrain0': 'La montagne. Que le feu vous accompagne.',
    'terrain1': 'L’île. Que la sagesse vous guide.',
    'terrain2': 'La forêt. Que la nature vous protège.',
    'terrain3': 'Le marais. Les ombres vous obéissent.',
    'terrain4': 'La plaine. Que la lumière vous éclaire.',
    'pris': 'Ce terrain est déjà pris. Choisissez-en un autre.',
    'pardon': 'Je n’ai pas compris. Répétez, je vous prie.',
    'ecoute': 'Je vous écoute.',
    'retour': 'Très bien, recommençons.',
    'fin': 'Tout est prêt. Que la partie commence !',
}
DEEP = 27 / 32  # lecture ralentie : voix plus grave (134 → 113 Hz) et timbre d'un homme plus grand

d = Path(sys.argv[1])
tts = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(vits=so.OfflineTtsVitsModelConfig(
    model=str(next(d.glob('*.onnx'))), tokens=str(d / 'tokens.txt'), data_dir=str(d / 'espeak-ng-data'), noise_scale=.5, noise_scale_w=.6), num_threads=4)))
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(3)
for name, text in LINES.items():
    a = tts.generate(text, sid=1, speed=1.08); sr = a.sample_rate
    x = resample_poly(np.array(a.samples, np.float64), 32, 27)
    loud = np.where(np.abs(x) > .01 * np.abs(x).max())[0]; x = x[max(0, loud[0] - 400):loud[-1] + 1500]
    # Salle de pierre : réflexions tirées au hasard, qui s'éteignent en 0,9 s.
    n = int(.9 * sr); t = np.arange(n) / sr
    room = rng.normal(0, 1, n) * np.exp(-t * 6.5) * (t > .018); room = sosfilt(butter(2, [250, 3200], 'band', fs=sr, output='sos'), room); room /= np.sqrt((room ** 2).sum())
    dry = np.concatenate([x, np.zeros(int(.55 * sr))])
    body = sosfilt(butter(1, 170, 'low', fs=sr, output='sos'), dry)
    y = dry + .5 * body + .17 * fftconvolve(dry, room)[:len(dry)]
    y *= np.minimum(1, (len(y) - np.arange(len(y))) / (.15 * sr))
    y = np.tanh(y / np.abs(y).max() * 1.6) * .92
    sf.write(OUT / f'{name}.mp3', y.astype(np.float32), sr, format='MP3', subtype='MPEG_LAYER_III')
    print(name, round(len(y) / sr, 1), 's', (OUT / f'{name}.mp3').stat().st_size // 1024, 'Ko')
