# Compteur PV Magic

Compteur de points de vie pour Magic: The Gathering, de 2 à 4 joueurs, en Classique (20 PV) ou Commander (40 PV). Paysages illustrés, sons, noms, décors, marqueurs, roulette pour le premier joueur et historique avec courbe des PV. Il s'installe sur l'écran d'accueil d'un téléphone et fonctionne hors ligne.

**Installer sur iPhone :** ouvrir la page dans Safari, puis Partager > Sur l'écran d'accueil.

## Modifier

Le code est dans `source/index.html`. Les fichiers à la racine sont générés :

```
python3 source/build.py
```

Police Gupter, sous licence SIL Open Font (texte dans `fonts/`).

Projet de fan, non affilié à Wizards of the Coast.

## Illustrations

Terrains de l'extension Unhinged, par John Avon, © Wizards of the Coast (images fournies par Scryfall).

Chaque joueur voyage dans son terrain : les peintures sont découpées en plans par `source/decoupe/decoupe.py` (à relancer seulement si une illustration change ; demande `numpy` et `opencv-python-headless`), puis une caméra avance sans fin entre ces plans, en WebGL. Le menu permet de couper l'animation. Sans WebGL 2 ou sur un téléphone trop lent, l'image fixe reste affichée.

Compteur PV Magic is unofficial Fan Content permitted under the Fan Content Policy. Not approved/endorsed by Wizards. Portions of the materials used are property of Wizards of the Coast. ©Wizards of the Coast LLC.
