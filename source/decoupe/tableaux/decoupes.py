"""Masques des sujets au premier plan : falaises, troncs, herbes, arbres morts."""
from outils import *
def foret(i):
    L=lum(i); C=lambda k:blur(cv2.morphologyEx(L,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k))),k/6)
    B=C(41); dark=sm(.16,.40,(B-L)/np.maximum(B-.05,.08))
    grass=sm(.755,.80,gy+(L-blur(L,14))*.25)
    cols=np.zeros_like(L)
    for r in (((0,.072,.196),(.5,.066,.198),(.9,.045,.205)),((0,.343,.385),(.45,.335,.385),(.82,.322,.384)),((0,.626,.651),(.4,.635,.663),(.6,.640,.678),(.82,.645,.686)),((0,.862,.935),(.3,.864,.94),(.82,.866,.955))):
        y,l,q=zip(*r); cols=np.maximum(cols,((gx>np.interp(gy,y,l))&(gx<np.interp(gy,y,q))&(gy<.84)).astype(np.float32))
    zone=sm(.30,.28,gx)+sm(.325,.33,gx)*sm(.392,.388,gx)+sm(.55,.57,gx)
    zone=zone*(1-(gx>.50)*(gx<.63)*(gy>.55)*(gy<.74))
    a=np.maximum(cols,big((np.maximum(dark*np.clip(zone,0,1)*(gy<.8),cols)>.35).astype(np.float32),1500)*dark*np.clip(zone,0,1)); return a,np.maximum(np.maximum(grass,sm(.785,.80,gy)),dark*sm(.735,.75,gy)*(gx>.30)*(gx<.60))  # les ronces dépassent de l'herbe
def marais(i):
    L=lum(i); B=blur(cv2.morphologyEx(L,cv2.MORPH_CLOSE,np.ones((141,141))),34); d=sm(.32,.55,(B-L)/np.maximum(B-.05,.08))
    return big(d*(gy<.74),1500)*d,B
def montagne(i):
    L=lum(i); near=sm(.33,.24,blur(L,2))
    lp=poly([(0,.38),(.055,.385),(.08,.42),(.125,.43),(.14,.48),(.215,.535),(.285,.587),(.315,.613),(.355,.618),(.38,.67),(.405,.71),(.425,.775),(.455,.84),(.50,.85),(.50,.91),(0,.91)])
    rp=poly([(1,.50),(.96,.535),(.925,.59),(.905,.645),(.885,.662),(.85,.672),(.815,.71),(.785,.76),(.76,.81),(.735,.86),(.735,.91),(1,.91)])
    def solid(p):
        m=np.maximum(p*near,cv2.erode(p,np.ones((121,121)))); m=cv2.morphologyEx((m>.5).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((15,15))); c,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); f=np.zeros_like(m); cv2.drawContours(f,[k for k in c if cv2.contourArea(k)>4000],-1,1,-1); return f.astype(np.float32)
    firs=sm(.40,.27,L)*(gy>.755)*(gx>.4)*(gx<.8)
    return np.maximum(np.maximum(solid(lp),solid(rp)),firs)
