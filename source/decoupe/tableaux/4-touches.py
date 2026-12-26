"""Texture de coups de pinceau, répétable, qui donne sa matière à l'eau, aux nuages et à la brume."""
from pathlib import Path
import numpy as np,cv2
r=np.random.default_rng(2); N=256; f=np.fft.fftfreq(N); X,Y=np.meshgrid(f,f); out=0
for sx,sy,k in ((11,5,1.),(6,3,.45),(20,9,.9)):
    n=np.fft.fft2(r.normal(size=(N,N))); g=np.exp(-2*np.pi**2*((sx*X)**2+(sy*Y)**2)); z=np.real(np.fft.ifft2(n*g)); out=out+k*z/z.std()
out=(out-out.mean())/out.std(); im=(np.clip(.5+out*.19,0,1)*255).astype(np.uint8); cv2.imwrite(str(Path(__file__).resolve().parents[2]/'art/touches.webp'),cv2.cvtColor(im,cv2.COLOR_GRAY2BGR),[cv2.IMWRITE_WEBP_QUALITY,88])
