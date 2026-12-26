"""Images fixes, montrées quand l'animation est coupée."""
from pathlib import Path
import cv2
from outils import load
for n in ('montagne','ile','foret','marais','plaine'):
    cv2.imwrite(str(Path(__file__).resolve().parents[2]/f'art/{n}.jpg'),cv2.resize(load(n)*255,(800,1075),interpolation=cv2.INTER_AREA).round().astype('uint8'),[cv2.IMWRITE_JPEG_QUALITY,82])
