"""the drawing's cloth at four times the size: the same clean layers as draw_clean, but with every fold edge and drawn line kept (hair, cords and outer outline taken out)"""
from draw_clean import *; from big import img
R0,R1,C0,C1=[int(round(v)) for v in ((GY-135/K)*4,(GY-81/K)*4,(CX-33/K)*4,(CX+33/K)*4)]       # window in the enlarged picture
def grow(m,cm): r=max(int(round(cm/K*4)),1); return cv2.dilate(m.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,)*2))>0
def up(m): return cv2.warpAffine(m.astype(np.float32),np.float32([[.25,0,(C0-1.5)/4],[0,.25,(R0-1.5)/4]]),(C1-C0,R1-R0),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
def layers4():
    """name -> (picture as float BGR, share that really comes from the drawing)"""
    o,(x,y)=layers(); sh=x.shape; I=img()[R0:R1,C0:C1].astype(np.float32); X=up(x); Y=up(y); v=I.mean(2); sat=I.max(2)-I.min(2)
    pol=lambda P:cv2.fillPoly(np.zeros(v.shape,np.uint8),[np.round(np.stack([((CX+np.array([p[0] for p in P])/K)*4+1.5-C0),((GY-np.array([p[1] for p in P])/K)*4+1.5-R0)],1)*16).astype(np.int32)],1,cv2.LINE_8,4)>0
    cord=np.zeros(v.shape,bool)
    for q in CORD: cord|=pol(q)
    cord=grow(cord,.10); brown=(sat>22)|((v<66)&(sat>9)&(Y>118.6)&(abs(X)<11.2)&(abs(X)>4.2)); lab,n=label(brown); k=np.bincount(lab.ravel()); k[0]=0; hair=grow(k[lab]>1400,.16)|pol([(-10.9,135),(-10.9,121.5),(-9.6,119.4),(-5.4,119.2),(-5.6,121.2),(-6.9,124),(-6.2,135)])|pol([(10.6,135),(10.5,121.5),(9.3,119.3),(5.2,119.2),(6.0,121.5),(6.0,135)])
    from scipy.ndimage import distance_transform_edt as edt
    ink_out=edt(up((~((img()[::4,::4].min(2)>247))).astype(np.uint8)[:sh[0],:sh[1]])>.5)*K/4         # cm to the paper
    side=pol(torso_poly()); r={}
    for n,M in (('torso',side&(edt(side)*K/4>np.where(Y<124,.60,.30))&(Y>83.45)),('sleeveL',pol(OUTL+INL[::-1])),('sleeveR',pol(OUTR+INR[::-1])),('hood',grow(up(o['hood'][1].astype(float))>.5,.12))):
        ok=M&~cord&~hair&(ink_out>.26); 
        if n[0]=='s': ok&=edt(M)*K/4>.16
        cover=edt(~(cord|hair))*K/4; w=(np.clip(edt(ok)*K/4/.10,0,1)*np.clip((cover-.05)/.45,0,1))[...,None].astype(np.float32); base=np.stack([up(o[n][0][...,c]) for c in range(3)],-1); r[n]=(I*w+base*(1-w),w[...,0])
    # everything grey in one picture, for the straight projection from the front: drawn creases, neck band and hood folds stay
    c,s=I,sat; skin=(I[...,2]-I[...,0]>26)&(v>120); lab,n=label(skin); k=np.bincount(lab.ravel()); k[0]=0; skin=k[lab]>300; hr=grow(k_hair(sat,v,X,Y),.14); box=lambda a,b,c,d:(X>a)&(X<b)&(Y>c)&(Y<d); hr|=box(-10.35,-9.8,127.3,131.2)|box(8.95,9.5,127.3,131.2)|box(-8.7,-5.8,120.6,126.6)|box(5.8,8.6,119.6,125.4); d=(v<70)&(Y>126.8)&(abs(X)<12.6); d=cv2.morphologyEx(d.astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(17,17)))>0; lining=grow(d,.22)
    ok=(ink_out>.20)&~grow(skin,.05)&~hr&~cord&~lining&(Y>83.45)&(s<30); near=edt(ok)*K/4; w=np.clip(near/.07,0,1)*np.clip((edt(~(cord|hr|lining))*K/4-.03)/.22,0,1); lo=cv2.resize(I,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA); wk=cv2.resize((w>.98).astype(np.float32),(lo.shape[1],lo.shape[0]),interpolation=cv2.INTER_AREA)>.9; f=fill(lo.astype(float),wk); base=cv2.resize(f.astype(np.float32),(I.shape[1],I.shape[0]),interpolation=cv2.INTER_CUBIC); w=w[...,None].astype(np.float32); r['all']=(I*w+base*(1-w),w[...,0]); r={n:(cv2.GaussianBlur(np.asarray(q,np.float32),(0,0),1.15),k) for n,(q,k) in r.items()}
    return o,r
def k_hair(sat,v,X,Y):
    b=((v<112)&(sat>9)&(Y>117.6)&(abs(X)<12)); lab,n=label(b); k=np.bincount(lab.ravel()); k[0]=0; b=k[lab]>1400; t=(v<70)&(Y>118.5)&(abs(X)<11.6)&(abs(X)>4.4)&(Y<127.5); lab,n=label(t|b); k=np.bincount(lab.ravel()); k[0]=0; hit=np.unique(lab[b]); return np.isin(lab,hit[hit>0])&(abs(X)<11.8)&(abs(X)>3.6)
def lut4(a,X,Y):
    """bilinear look-up at cm positions"""
    X=np.asarray(X,float); sh=X.shape; mx=((CX+X.ravel()/K)*4+1.5-C0).astype(np.float32); my=((GY-np.asarray(Y,float).ravel()/K)*4+1.5-R0).astype(np.float32); n=len(mx); w=4096; p=(-n)%w; mx=np.r_[mx,np.zeros(p,np.float32)].reshape(-1,w); my=np.r_[my,np.zeros(p,np.float32)].reshape(-1,w)
    r=cv2.remap(a.astype(np.float32),mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); return r.reshape((-1,)+a.shape[2:])[:n].reshape(sh+a.shape[2:])
if __name__=='__main__':
    o,r=layers4(); ims=[cv2.resize(np.clip(r[n][0]*(.55+.45*r[n][1][...,None])+(1-r[n][1][...,None])*np.array([30,0,20]),0,255).astype(np.uint8),None,fx=.45,fy=.45,interpolation=cv2.INTER_AREA) for n in ('all',)]; q=np.clip(r['all'][0],0,255).astype(np.uint8); a=q[:900,560:1640]; cv2.imwrite(S+'cl4.png',np.hstack([cv2.resize(ims[0][:405,252:738],(1080,900)),a]))
