"""Sépare les tableaux restaurés en plans : python 2-plans.py montagne ile foret marais plaine
Écrit dans source/art : <terrain>-fond.webp, <terrain>-avant.webp et <terrain>-carte.webp (profondeur et mouvement)."""
from decoupes import *
from pathlib import Path
OUT=Path(__file__).resolve().parents[2]/'art'
def pick(xs,vs): return np.interp(gx,xs,vs).astype(np.float32)
def save(n,i,back,rgb,a,Db,Df,sway,water,air):
    q=lambda v:[cv2.IMWRITE_WEBP_QUALITY,v]; u8=lambda x:(np.clip(x,0,1)*255).round().astype(np.uint8)
    cv2.imwrite(str(OUT/f'{n}-fond.webp'),u8(back),q(86))
    if a is not None: cv2.imwrite(str(OUT/f'{n}-avant.webp'),u8(np.dstack([rgb,a])),q(86))
    # carte : à gauche profondeur du fond (rouge) et de l'avant (vert) ; à droite vent, eau, air
    z=np.zeros_like(gx); s=lambda *c:cv2.resize(np.dstack(c)[...,::-1],(480,645),interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(OUT/f'{n}-carte.webp'),u8(np.hstack([s(Db,Df if Df is not None else z,z),s(sway,water,air)])),q(101))
    np.savez_compressed(f'p-{n}.npz',back=u8(back),a=u8(a if a is not None else z),rgb=u8(rgb if rgb is not None else back))
    print(n,[f'{f.name} {f.stat().st_size//1024}K' for f in sorted(OUT.glob(f'{n}-*'))],flush=True)
def montagne():
    i=load('montagne'); a=np.maximum(montagne_(i),sm(.852,.866,gy)); a=np.where(gy>.87,1,a); hole=grow(a>.05,9); back=inpaint(i,hole)
    R=i[...,2]; rock=big(np.maximum(sm(.80,.70,blur(back[...,2],1.5)),sm(.0,.08,back[...,0]-back[...,2]+.05))*(gy>.14),20000); far=poly([(.72,.75),(.745,.52),(.80,.44),(.80,.25),(1,.25),(1,.9),(.72,.9)])
    tall=grow(poly([(.80,.52),(.82,.30),(.95,.30),(.99,.50),(.93,.55)])*(sm(.94,.88,blur(back[...,2],2))),3)
    Db=np.maximum(rock*(.24-.10*far),.11*tall); Db=blur(grow(Db,4),4)+.01+.04*sm(.6,.9,gy)
    Df=pick([0,.40,.50,.72,.78,1],[.64,.56,.42,.42,.52,.58]); Df=Df*(1-sm(.84,.90,gy))+(.42+.55*sm(.86,1.02,gy))*sm(.84,.90,gy)
    F=np.maximum(blur(a,.8)*1.0,0); firs=(gx>.42)*(gx<.78)*sm(.75,.77,gy)*sm(.88,.85,gy)
    save('montagne',i,back,spread(i,a),F,Db,Df,.45*firs,sm(.898,.915,gy),np.clip(1-blur(rock,3)-blur(tall,3)*.8,0,1))
def foret():
    i=load('foret'); a,g=foret_(i); L=lum(i); hole=grow(np.maximum((a>.12),g>.25),7); back=inpaint(i,hole); full=np.maximum(a,g)
    Df=pick([0,.26,.31,.42,.55,.68,.74,1],[.82,.80,.44,.44,.44,.46,.72,.74]); gr=.42+.58*sm(.74,1.04,gy); k=sm(.74,.81,gy); Df=blur(Df*(1-k)+gr*k,8)
    leaf=sm(.40,.44,gx)*sm(.64,.60,gx)*sm(.44,.50,gy)*sm(.78,.72,gy)
    cols=cv2.erode((a>.6).astype(np.float32),np.ones((31,31))); branch=np.clip(a-grow(cols,18),0,1)
    save('foret',i,back,spread(i,full,4),full,blur(.08+.10*leaf+.08*sm(.36,.38,gx)*sm(.44,.42,gx),12),Df,np.clip(.55*blur(leaf,6)*(1-full)+.35*blur(branch,8)+sm(.90,.80,gy)*sm(.75,.80,gy)+.35*sm(.86,.95,gy),0,1),0*gx,(1-.4*leaf)*sm(.9,.6,gy))
def marais():
    i=load('marais'); a,B=marais_(i); bank=sm(.665,.70,gy+(blur(lum(i),20)-lum(i))*.1); hole=grow(np.maximum(a>.10,bank>.25),7); back=inpaint(i,hole); full=np.maximum(a,bank)
    Df=pick([0,.27,.33,.47,.55,.68,.74,1],[.76,.70,.50,.48,.46,.46,.70,.74]); k=sm(.60,.74,gy); Df=blur(Df*(1-k)+(.36+.64*sm(.62,1.04,gy))*k,8)
    L=blur(lum(i),10); water=sm(.70,.735,gy)*np.clip(sm(.10,.20,L)+sm(.80,.95,gy)*sm(.30,.40,gx),0,1)
    save('marais',i,back,spread(i,full,4),full,blur(.02+.12*sm(.45,.7,gy),6),Df,np.clip(.8*blur(a,5)*sm(.62,.30,gy),0,1),blur(water,6),sm(.95,.62,gy))
def ile():
    i=load('ile'); land=sm(-.02,.05,blur(i[...,1]-i[...,0],2)+.02*(lum(i)<.16)+.11*sm(.30,.16,lum(i))*sm(.23,.30,gy)); land=big(cv2.morphologyEx((land>.5).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((21,21))).astype(np.float32)*(gy>.24)*(gy<.86),1500)
    far=((gy>.19)*(gy<.245)*(gx>.15)*(gx<.44)*sm(.02,.05,blur(lum(i),40)-blur(lum(i),2))).astype(np.float32)
    Db=.06+.80*gy**1.1+.07*blur(land,14); save('ile',i,i,None,None,blur(Db.astype(np.float32),3),None,.30*blur(land,5),1-np.clip(blur(land,7)+far,0,1),sm(.34,.05,gy))
def plaine():
    i=load('plaine'); D=np.where(gy<.31,.01+.03*sm(.27,.31,gy),.05+.95*sm(.28,1.15,gy)**1.15).astype(np.float32); save('plaine',i,i,None,None,blur(D,10),None,.5*sm(.335,.35,gy)*sm(.43,.40,gy),0*gx,sm(.325,.285,gy))
import decoupes
montagne_,foret_,marais_=decoupes.montagne,decoupes.foret,decoupes.marais
if __name__=='__main__':
    for n in sys.argv[1:]: globals()[n]()
