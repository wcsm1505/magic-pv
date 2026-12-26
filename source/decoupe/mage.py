"""Découpe le portrait du mage (source/decoupe/mage.jpg) en deux plans : le mage détouré et le fond reconstitué derrière lui.
À relancer seulement si le portrait change : python3 source/decoupe/mage.py (demande numpy et opencv-python-headless)."""
from pathlib import Path
import cv2, numpy as np

ART = Path(__file__).resolve().parent.parent / 'art'
im = cv2.imread(str(Path(__file__).with_name('mage.jpg'))); h, w = im.shape[:2]
soft = cv2.GaussianBlur(im, (0, 0), 1)  # retire la trame d'impression du scan, puis ravive les contours
im = np.clip(soft.astype(np.float32) * 1.7 - cv2.GaussianBlur(soft, (0, 0), 2.2).astype(np.float32) * .7, 0, 255).astype(np.uint8)
im = cv2.fastNlMeansDenoisingColored(im, None, 5, 6, 5, 11)

m = np.full((h, w), cv2.GC_BGD, np.uint8)
def zone(points, kind): cv2.fillPoly(m, [np.array(points, np.int32)], kind)
zone([(262, 70), (290, 20), (345, 0), (400, 25), (415, 95), (405, 130), (470, 145), (500, 170), (512, 200), (505, 240), (570, 320), (571, 460), (205, 460), (218, 300), (210, 235), (235, 205), (285, 190), (272, 120)], cv2.GC_PR_FGD)
zone([(290, 60), (320, 25), (365, 30), (385, 80), (375, 125), (440, 165), (485, 190), (490, 260), (540, 330), (545, 450), (235, 450), (240, 280), (235, 240), (290, 200), (295, 130)], cv2.GC_FGD)
cv2.grabCut(im, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
a = ((m == 1) | (m == 3)).astype(np.uint8)
_, l, s, _ = cv2.connectedComponentsWithStats(a); a = (l == 1 + s[1:, 4].argmax()).astype(np.uint8)
a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))

back = cv2.inpaint(im, cv2.dilate(a, np.ones((9, 9), np.uint8)), 7, cv2.INPAINT_TELEA)
hole = cv2.GaussianBlur(cv2.erode(a, np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 9)[..., None]
back = (back * (1 - hole) + cv2.GaussianBlur(back, (0, 0), 12) * hole).astype(np.uint8)
cv2.imwrite(str(ART / 'mage-fond.jpg'), back, [cv2.IMWRITE_JPEG_QUALITY, 86])
big = cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
edge = cv2.resize(cv2.GaussianBlur(a.astype(np.float32), (0, 0), .9), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
alpha = np.clip((edge - .45) / .4, 0, 1) * 255
cv2.imwrite(str(ART / 'mage-plan.webp'), np.dstack([big, alpha.astype(np.uint8)]), [cv2.IMWRITE_WEBP_QUALITY, 84])
