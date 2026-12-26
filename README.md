# Compteur PV Magic

Compteur de points de vie pour Magic: The Gathering, de 1 à 4 joueurs, en Classique (20 PV) ou Commander (40 PV). Paysages illustrés, sons, noms, décors, marqueurs, roulette pour le premier joueur et historique avec courbe des PV. Il s'installe sur l'écran d'accueil d'un téléphone et fonctionne hors ligne.

**Installer sur iPhone :** ouvrir la page dans Safari, puis Partager > Sur l'écran d'accueil.

## Accueil du mage

À l'ouverture, un mage demande le nombre de joueurs, puis le nom et le terrain de chacun, et comprend les réponses parlées. Il parle une langue inventée, sous-titrée, puis disparaît. Dire « non » corrige la réponse précédente ; chaque question a aussi ses boutons. La reconnaissance tourne dans le téléphone : aucun son n'est envoyé. Le premier accueil télécharge 52 Mo (`voix/vosk.js` et `voix/fr.tar.gz`), gardés ensuite sur l'appareil. Le mage se présente à chaque ouverture ; un bouton permet de reprendre la partie en cours. L'accueil se coupe dans le menu.

Les répliques sont produites par `source/decoupe/voix.py` et le portrait par `source/decoupe/mage.py`. Licences des voix : `voix/LICENCES.md`.

## Modifier

Le code est dans `source/index.html`. Les fichiers à la racine sont générés :

```
python3 source/build.py
```

Police Gupter, sous licence SIL Open Font (texte dans `fonts/`).

Projet de fan, non affilié à Wizards of the Coast.

## Illustrations

Terrains de l'extension Unhinged, par John Avon, et « Barrin, Master Wizard » (Urza's Saga), par Michael Sutfin, © Wizards of the Coast (images fournies par Scryfall).

Chaque joueur a une peinture vivante : le tableau est restauré, puis séparé en deux plans, l'arrière étant repeint derrière les arbres et les rochers. Une carte donne la profondeur de chaque point et ce qui l'anime (vent, eau, air). La caméra s'y promène par un chemin fermé, en WebGL. Rien ne réagit aux appuis. Les outils sont dans `source/decoupe/tableaux/`, à relancer seulement si une illustration change. Le menu permet de couper l'animation. Sans WebGL 2 ou sur un téléphone trop lent, l'image fixe reste affichée.

## Sons

Tambour de guerre à chaque point perdu, harpe à chaque point gagné, cloche ou longue harpe pour dix points : tout vient d'instruments enregistrés, sans voix. Tout est produit par `source/decoupe/sons.py`, sauf la fanfare de victoire, synthétisée par la page. Licences : `sons/LICENCES.md`.

Compteur PV Magic is unofficial Fan Content permitted under the Fan Content Policy. Not approved/endorsed by Wizards. Portions of the materials used are property of Wizards of the Coast. ©Wizards of the Coast LLC.
