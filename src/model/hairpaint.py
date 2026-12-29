"""the painted front of the hair, taken from the enlarged drawing: only hair pixels, brows and lashes removed, colours carried on under neighbouring shapes -> hair_front.jpg"""
import hairA,cv2,numpy as np; from hairD import SIL,DL,DR; from big import img; from draw_clean import K,GY,CX; from texlib import save
from scipy.ndimage import distance_transform_edt as edt,gaussian_filter as gf
X0,X1,Y0,Y1,PX=-12.5,12.5,115.,161.5,30          # window in body cm, pixels per cm
k4=K/4; px=lambda x:(CX+np.asarray(x,float)/K)*4+1.5; py=lambda y:(GY-np.asarray(y,float)/K)*4+1.5
FR=[(-2.0,157.5),(-3.0,155),(-3.42,152),(-3.36,150),(-3.26,149),(-3.16,148),(-2.98,147),(-2.72,146),(-2.35,145.2),(-1.85,144.5),(-1.45,144.12),(-1.12,144.0),(-1.2,144.45),(-.85,144.35),(-.5,144.2),(.04,144.15),(.3,144.25),(.56,144.18),(.7,144.25),(1.1,144.33),(1.35,144.24),(1.6,144.3),(1.85,144.6),(2.12,145.1),(2.36,146),(2.5,147),(2.56,148),(2.62,149),(2.66,150),(2.62,152),(2.4,155),(1.9,157.5)]
def poly(pts,sh,grow=0.):
    m=np.zeros(sh,np.uint8); cv2.fillPoly(m,[np.round(np.stack([px([p[0] for p in pts]),py([p[1] for p in pts])],1)*8).astype(np.int32)],1,shift=3); r=int(round(grow/k4)); return cv2.dilate(m,np.ones((2*r+1,)*2,np.uint8)) if r>0 else m
def masks():
    I=img(); sh=I.shape[:2]; g=I.astype(float); dark=(g[...,2]<172)&~((g[...,2]>150)&(g[...,2]-g[...,0]>60))
    loop=lambda a,b:list(a)+list(b)[::-1]; sl=[poly(loop(q['inner'],q['outer']),sh,.12) for q in (hairA.SLL,hairA.SLR)]; sb=[poly(loop(q['inner'],q['outer']),sh,.05) for q in (hairA.SBL,hairA.SBR)]; fr=poly(FR,sh,.04)
    ys=np.r_[np.arange(133.5,160,.5),160.2]; w=SIL(ys); top=poly(loop([(-a-DL(y),y) for a,y in zip(w,ys)],[(a+DR(y),y) for a,y in zip(w,ys)]),sh,.05); yy=(GY-(np.arange(sh[0])-1.5)/4)*K; xx=((np.arange(sh[1])-1.5)/4-CX)*K; Xg,Yg=np.meshgrid(xx,yy)
    back=(top>0)&((abs(Xg)>np.interp(Yg,[144,146,148,150,152,155],[8.9,8.8,8.5,7.6,7.,6.]))|(Yg>np.interp(abs(Xg),[0,2.6,3.6,4.6,5.6,7],[152.3,152.3,153.4,154.2,154.6,155])))&(Yg>134.6)     # crown and the hair outside the side locks
    m=(back|(sl[0]>0)|(sl[1]>0)|(sb[0]>0)|(sb[1]>0)|(fr>0)); hair=m&dark; hair=cv2.morphologyEx(hair.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))>0; hair&=m
    L=g@[.114,.587,.299]; ring=((abs(Xg)<5.2)&(Yg>150.5))|((Yg>153.)&(cv2.erode(top,np.ones((41,41),np.uint8))>0)); hair&=~((L>104)&~ring&~(fr>0)); warm=(g[...,2]-g[...,0]>44)&(g[...,2]>112); hair&=~(warm&~ring&~(fr>0))   # neither paper, cloth nor skin at the edges
    hair&=~((g[...,2]-g[...,0]>58)&(g[...,2]>125)&~ring)   # skin in the gaps of the fringe
    part=(abs(Xg)<.75)&(Yg>158.0)&(Yg<160.0); hair|=part&(top>0)&~(g.min(2)>250)                    # the parting keeps its skin line
    return I,hair,Xg,Yg
def close(J,f):
    """drawn lines taken out: every column is bridged from above to below"""
    J=J.astype(float); g=cv2.dilate(f.astype(np.uint8),np.ones((5,3),np.uint8))>0; r=np.arange(len(J))
    for c in np.where(g.any(0))[0]:
        m=g[:,c]; k=~m
        for q in range(3): J[m,c,q]=np.interp(r[m],r[k],J[k,c,q])
    return J
def paint():
    I,hair,Xg,Yg=masks(); fix=np.zeros(hair.shape,np.uint8)
    def line(p,w):
        q=np.round(np.stack([px([a[0] for a in p]),py([a[1] for a in p])],1)*8).astype(np.int32); cv2.polylines(fix,[q],False,1,int(round(w/k4)),shift=3)
    line([(-6.45,147.9),(-5.8,148.08),(-5.0,148.28),(-3.6,148.52),(-3.0,148.55),(-2.1,148.52)],.26); line([(1.95,148.58),(3.0,148.6),(3.8,148.55),(4.6,148.45),(5.4,148.3),(6.0,148.12)],.24); line([(-7.45,145.35),(-7.1,145.2),(-6.7,145.35)],.34); line([(6.6,145.45),(7.0,145.35)],.3)
    er=cv2.erode(hair.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))>0; er|=hair&(Yg>158.3)&(abs(Xg)<.75)
    y0,y1,x0,x1=[int(v) for v in (py(Y1),py(Y0),px(X0),px(X1))]; J=I[y0:y1,x0:x1].copy(); h=er[y0:y1,x0:x1]; f=fix[y0:y1,x0:x1]>0; J=close(J,f)
    L=J@[.114,.587,.299]; yy=Yg[y0:y1,x0:x1]; good=h&((L<78)|(yy>151)); d,(iy,ix)=edt(~good,return_indices=True); iy=np.where(h,np.arange(h.shape[0])[:,None],iy); ix=np.where(h,np.arange(h.shape[1])[None],ix); d=np.where(h,0,d); F=J[iy,ix].astype(float)
    # outside the hair the nearest colour is carried on, calmer the further it goes
    w=np.clip(d/12,0,1)[...,None]; hw=h.astype(float); s=6.; lo=np.stack([gf(J[...,c]*hw,s)/np.maximum(gf(hw,s),1e-4) for c in range(3)],-1)[iy,ix]; F=F*(1-w)+lo*w; dl=edt(~hair[y0:y1,x0:x1])*k4; lw=((yy<158.)*np.where(h,0,np.clip(d/3,0,1))*np.clip(1-(dl-.16)/.16,0,1))[...,None]; F=F*(1-lw)+np.array([24.,19,24])*lw; H=int((Y1-Y0)*PX); W=int((X1-X0)*PX); O=cv2.resize(F.astype(np.float32),(W,H),interpolation=cv2.INTER_AREA); M=cv2.resize(h.astype(np.float32),(W,H),interpolation=cv2.INTER_AREA); return O,M
if __name__=='__main__':
    import os; O,M=paint(); S='../out/r/'; D='../../viewer/assets/'; cv2.imwrite(D+'hair_front.jpg',O,[cv2.IMWRITE_JPEG_QUALITY,88]); print(O.shape,os.path.getsize(D+'hair_front.jpg')//1024,'KB'); cv2.imwrite(S+'hp.png',np.hstack([O,O*M[...,None]+255*(1-M[...,None])]))
