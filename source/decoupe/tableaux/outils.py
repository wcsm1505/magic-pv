"""Outils communs. Modèle : big-lama.pt (LaMa, Apache 2.0 ; github.com/Sanster/models), dans le dossier courant, pour repeindre l'arrière-plan."""
from pathlib import Path
import cv2,numpy as np,torch,sys,time
W,H=1280,1720
gx,gy=np.meshgrid((np.arange(W)+.5)/W,(np.arange(H)+.5)/H); gx=gx.astype(np.float32); gy=gy.astype(np.float32)
lum=lambda i:i@np.array([.15,.55,.30],np.float32)
def sm(a,b,x): x=np.clip((x-a)/(b-a),0,1); return (x*x*(3-2*x)).astype(np.float32)
blur=lambda x,s:cv2.GaussianBlur(x,(0,0),s)
def load(n):  # tableau restauré, avec les couleurs exactes du scan
    i=cv2.resize(cv2.imread(f'hd-{n}.png'),(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255
    o=cv2.resize(cv2.imread(str(Path(__file__).with_name(f'{n}.jpg')))[6:-6,6:-6],(W,H),interpolation=cv2.INTER_CUBIC).astype(np.float32)/255
    return np.clip(i+blur(o,9)-blur(i,9),0,1)
def poly(p):
    m=np.zeros((H,W),np.uint8); cv2.fillPoly(m,[np.int32([(x*W,y*H) for x,y in p])],1); return m.astype(np.float32)
def big(m,area):
    n,l,s,_=cv2.connectedComponentsWithStats((m>.5).astype(np.uint8)); k=np.zeros(n,np.float32); k[1:]=s[1:,4]>area; return k[l]
def grow(m,r): return cv2.dilate(m.astype(np.float32),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)))
lama=None
def inpaint(img,hole,w=640):
    global lama
    lama=lama or torch.jit.load('big-lama.pt',map_location='cpu').eval(); h=int(w*H/W)//8*8
    a=cv2.resize(img,(w,h),interpolation=cv2.INTER_AREA); m=(cv2.resize(hole.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA)>.02).astype(np.float32)
    with torch.inference_mode(): o=lama(torch.from_numpy(a[...,::-1].copy()).permute(2,0,1)[None],torch.from_numpy(m)[None,None])[0].permute(1,2,0).numpy()[...,::-1]
    o=cv2.resize(np.clip(o,0,1).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC); s=blur(grow(hole,3),3)[...,None]
    return np.clip(img*(1-s)+o*s,0,1)
def spread(rgb,a,s=6):  # couleur du sujet prolongée hors de ses bords
    w=(a>.93).astype(np.float32); out=rgb*w[...,None]; done=w.copy()
    for k in (s/3,s,s*3,s*10,s*40):
        ww=blur(w,k); v=blur(rgb*w[...,None],k)/np.maximum(ww,1e-5)[...,None]; t=np.clip(ww*20,0,1)*(1-done); out+=v*t[...,None]; done+=t
    return np.clip(out/np.maximum(done,1e-4)[...,None],0,1)
def matte(img,back,F,lo=.08,hi=.85):
    B,L=lum(back),lum(img); a=(B-L)/np.maximum(B-F,.05); return np.clip((a-lo)/(hi-lo),0,1)
