"""Restaure un tableau (trame d'impression retirée, finesse x4) avec Real-ESRGAN : python 1-restaurer.py montagne,ile .7
Modèle : RealESRGAN_x4plus.pth (github.com/xinntao/Real-ESRGAN, BSD-3), dans le dossier courant, où sont écrits les hd-*.png."""
from pathlib import Path
import torch,torch.nn as nn,torch.nn.functional as F,cv2,numpy as np,sys,time
class D(nn.Module):
    def __init__(s,n=64,g=32):
        super().__init__()
        for k in range(5): setattr(s,f'conv{k+1}',nn.Conv2d(n+k*g,g if k<4 else n,3,1,1))
    def forward(s,x):
        L=[x]
        for k in range(4): L.append(F.leaky_relu(getattr(s,f'conv{k+1}')(torch.cat(L,1)),.2))
        return s.conv5(torch.cat(L,1))*.2+x
class R(nn.Module):
    def __init__(s): super().__init__(); s.rdb1,s.rdb2,s.rdb3=D(),D(),D()
    def forward(s,x): return s.rdb3(s.rdb2(s.rdb1(x)))*.2+x
class N(nn.Module):
    def __init__(s):
        super().__init__(); c=lambda a,b:nn.Conv2d(a,b,3,1,1)
        s.conv_first=c(3,64); s.body=nn.Sequential(*[R() for _ in range(23)]); s.conv_body=c(64,64); s.conv_up1=c(64,64); s.conv_up2=c(64,64); s.conv_hr=c(64,64); s.conv_last=c(64,3)
    def forward(s,x):
        f=s.conv_first(x); f=f+s.conv_body(s.body(f)); l=lambda x:F.leaky_relu(x,.2); u=lambda x:F.interpolate(x,scale_factor=2,mode='nearest')
        return s.conv_last(l(s.conv_hr(l(s.conv_up2(u(l(s.conv_up1(u(f)))))))))
net=N(); net.load_state_dict(torch.load('RealESRGAN_x4plus.pth',weights_only=True)['params_ema']); net.eval()
def up(img):
    x=torch.from_numpy(img[...,::-1].copy()).permute(2,0,1)[None].float()/255; h,w=img.shape[:2]; out=torch.zeros(1,3,h*4,w*4); T=160;P=12
    with torch.inference_mode():
        for y in range(0,h,T):
            for X in range(0,w,T):
                a,b=max(0,y-P),max(0,X-P); t=net(x[:,:,a:min(h,y+T+P),b:min(w,X+T+P)]); H,W=min(T,h-y),min(T,w-X)
                out[:,:,y*4:(y+H)*4,X*4:(X+W)*4]=t[:,:,(y-a)*4:(y-a+H)*4,(X-b)*4:(X-b+W)*4]
    return (out[0].clamp(0,1).permute(1,2,0).numpy()[...,::-1]*255).round().astype(np.uint8)
def load(n):
    i=cv2.imread(str(Path(__file__).with_name(f'{n}.jpg'))); return i[6:-6,6:-6]
if __name__=='__main__':
    if sys.argv[1]=='test':
        for n,(x,y) in {'montagne':(60,130),'marais':(0,120),'foret':(250,380)}.items():
            i=load(n); row=[]
            for s in (1,.7,.5):
                t=time.time(); j=cv2.resize(i,None,fx=s,fy=s,interpolation=cv2.INTER_AREA) if s<1 else i
                c=j[int(y*s):int((y+200)*s),int(x*s):int((x+200)*s)]; o=up(c); row.append(cv2.resize(o,(620,620),interpolation=cv2.INTER_AREA)); print(n,s,round(time.time()-t,1),flush=True)
            cv2.imwrite(f'test-{n}.png',np.hstack([cv2.resize(i[y:y+200,x:x+200],(620,620),interpolation=cv2.INTER_CUBIC)]+row))
    else:
        s=float(sys.argv[2])
        for n in sys.argv[1].split(','):
            t=time.time(); i=load(n); o=up(cv2.resize(i,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)); cv2.imwrite(f'hd-{n}.png',o); print(n,o.shape,round(time.time()-t),flush=True)
