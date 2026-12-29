"""face colours read from the enlarged drawing: skin tones, blush and the cheek strokes, freed of hair, eyes, drawn lines and cast shadows, made symmetric -> facepaint.npz (RGB, 50 px/cm, x 0..8, y 132..152)"""
import numpy as np,cv2; from big import crop; from sculpt import st; from eyes import EYE_UP,EYE_LO,LASH_UP,WEDGE
PX=50; X0,X1,Y0,Y1=0,8,132,152
def side(sg):
    I=crop(sg*4.,142.,20.,(400,1000)).astype(np.float32)[...,::-1]; return I if sg>0 else I[:,::-1]
def g(a,s): return cv2.GaussianBlur(a,(0,0),s*PX)
def norm(I,m,s): w=g(m,s); return g(I*m[...,None],s)/np.maximum(w,1e-6)[...,None],w
if __name__=='__main__':
    h,w=(Y1-Y0)*PX,(X1-X0)*PX; y=Y1-(np.arange(h)+.5)/PX; x=X0+(np.arange(w)+.5)/PX; x,y=np.meshgrid(x,y); er=lambda m,r:cv2.erode(m.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(2*r*PX)+1,)*2)).astype(bool); I_=[side(1),side(-1)]; M_=[]
    for I in I_:
        r,gn,b=I[...,0],I[...,1],I[...,2]; skin=(r>232)&(gn>150)&(b>128); m=er(skin,.10); poly=np.array(LASH_UP+[(7.2,145.0)]+WEDGE['out'][1:]+EYE_LO[::-1],float); e=np.zeros((h,w),np.uint8); cv2.fillPoly(e,[np.round(np.c_[(poly[:,0]-X0)*PX,(Y1-poly[:,1])*PX]).astype(np.int32)],1); m&=~cv2.dilate(e,np.ones((13,13),np.uint8)).astype(bool)
        m&=~((x<.35)&(y>140.9)&(y<141.75)); m&=~((x<1.85)&(y>138.45)&(y<139.2)); m&=(y<143.6)|((x<1.9)&(y<144.6)); jaw=np.interp(y,[134.2,135,136,137,138,139,140,141,142,143,144],[1.2,2.9,4.1,4.85,5.45,5.95,6.3,6.6,6.75,6.8,6.8]); m&=x<jaw-.28; m&=y>134.6; M_.append(m.astype(np.float32))
    F=np.array([254.,224,206]); lo,W=norm(np.concatenate([I_[0],I_[1]],0),np.concatenate(M_,0),.30) if 0 else (None,None)
    num=sum(g(I*m[...,None],.28) for I,m in zip(I_,M_)); den=sum(g(m,.28) for m in M_); L=num/np.maximum(den,1e-6)[...,None]; ok=np.clip(den/.25,0,1)
    for s in (.6,1.1,2.,3.5): n2=sum(g(I*m[...,None],s) for I,m in zip(I_,M_)); d2=sum(g(m,s) for m in M_); c=n2/np.maximum(d2,1e-6)[...,None]; L=L*ok[...,None]+c*(1-ok[...,None]); ok=np.maximum(ok,np.clip(d2/.05,0,1))
    L=g(L,.10)
    # cheek strokes: what the picture has beyond its soft part, from the side where they are drawn most fully
    a,m=I_[0],M_[0]; sm,ww=norm(a,m,.34); d=(a-sm)*(m*np.clip(ww/.5,0,1))[...,None]; win=st(2.5,3.0,x)*st(6.5,6.1,x)*st(139.75,140.2,y)*st(143.05,142.7,y); d=np.clip(d,-60,8)*win[...,None]; out=L+d*1.05
    # nose spot
    q=np.hypot((x)/1.03,(y-142.45)/np.where(y>142.45,.88,.78)); sp=st(1.22,.62,q)[...,None]; base=L.copy(); k=(x<1.6)&(y>141.2)&(y<143.6); mm=np.where(k,0.,1.).astype(np.float32); f,_=norm(L*1.,mm*(M_[0]+M_[1]>0),.7); out=np.where(k[...,None],f+(out-f)*st(1.1,1.6,x)[...,None],out); out=out+(np.array([253.,205,190])-out)*(.92*sp)
    out=out+(F-out)*np.maximum(st(143.4,145.6,y)*1.,st(135.6,134.4,y))[...,None]; np.savez_compressed('facepaint.npz',C=out.astype(np.float16),F=F); S='../out/r/'; cv2.imwrite(S+'fp.png',np.hstack([I_[1][...,::-1],I_[0][...,::-1],np.repeat(M_[0][...,None]*255,3,2),out[...,::-1]])[150:950])
    for n,p in dict(cheek=(6.2,142.4),cheek2=(5.,141.5),mid=(3.,141.),lip=(0.3,140.3),chin=(0.5,136.),jaw=(4.5,138.2),fore=(3,147)).items(): print(n,out[int((Y1-p[1])*PX),int(p[0]*PX)].round().astype(int).tolist(),'drawn',I_[0][int((Y1-p[1])*PX),int(p[0]*PX)].astype(int).tolist(),I_[1][int((Y1-p[1])*PX),int(p[0]*PX)].astype(int).tolist())
