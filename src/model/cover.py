"""previews of the mannequin always wear a plain sports top and shorts. The cloth is laid over the body (taut, spanning hollows like real sportswear) and replaces the skin there; hems are cut per pixel"""
import tools
from mesh2 import *; from sculpt import *; import numpy as np, cv2
from rast import cam,_rast,sheet
SKIN=np.array([1.,.905,.86]); SHADE=np.array([.93,.755,.715]); CLOTH=np.array([.30,.32,.37]); BG=np.array([.80,.81,.83])
def marks(X,neck=122.6,hem=104.,waist=96.5,leg=73.):
    """signed distance-like fields, > 0 on cloth"""
    ax,y,z=abs(X[:,0]),X[:,1],X[:,2]; up=np.where(z>-1.5,neck+np.maximum(ax-3.2,0)**1.55*1.05,125.+np.maximum(ax-3.4,0)**1.5*.9); arm=np.where(z>.5,10.2+2.6*st(126.5,121.5,y),10.2)+np.maximum(119.5-y,0)*3-ax
    return np.minimum(np.minimum(y-hem,up-y),arm),np.minimum(waist-y,y-leg)
def dressed(X,Q,L,wa,off=.32,top_kw={}):
    F=tris(X,Q); N=normals(X,F); n=len(X); a,b=marks(X); b=np.where(wa>.05,-9,b); a=np.where((wa>.5)&(X[:,1]<119),-9,a); P=X.copy(); ax,y,z=abs(X[:,0]),X[:,1],X[:,2]
    f=(a>-1)&(z>2); ys=np.arange(100,134,.5); zm=np.array([z[f&(abs(y-v)<.9)].max() if (f&(abs(y-v)<.9)).any() else 0. for v in ys]); zm=np.convolve(np.pad(zm,4,'edge'),np.ones(9)/9,'valid'); br=np.interp(y,ys,zm)-.4-.020*ax**2; w=st(-1.5,3.,a)*st(2,5,z)*st(106,111,y); P[:,2]=np.where(w>0,z+np.maximum(br-z,0)*w,z)
    for fld,it in ((a,60),(b,30)):
        s=st(-.4,1.2,fld)
        for _ in range(it): P=P+(L@P-P)*(.6*s)[:,None]; d=((P-X)*N).sum(1); P=P+N*(np.maximum(off*st(-.5,.6,fld)-d,0)*(fld>-1))[:,None]
    M,Q2=cc(n,Q); V=M@P; c=np.maximum(*marks(M@X)); c=np.where((M@wa>.05)&(V[:,1]<100),-9,c); c=np.where((M@wa>.5)&(V[:,1]<119),-9,c); f=tris(V,Q2); return [dict(V=V,F=f,N=normals(V,f),c=c)]
def look(ms,az=0,el=0,center=(0,80,0),span=166,size=(560,1000),ss=2,line=True):
    """bright two tone picture close to the viewer, with a soft contour"""
    W,H=size[0]*ss,size[1]*ss; R=cam(az,el); c=np.asarray(center,float); zb=np.full((H,W),1e9); nn=np.zeros((H,W,3)); cb=np.zeros((H,W,3)); eb=np.zeros((H,W),np.uint8); k=H/span
    for m in ms:
        p=(m['V']-c)@R.T; P=np.stack([W/2+p[:,0]*k,H/2-p[:,1]*k,-p[:,2]],1); C=np.stack([m.get('c',np.full(len(p),-9.)),np.zeros(len(p)),np.zeros(len(p))],1); _rast(P,m['F'].astype(np.int64),(m['N']@R.T).astype(float),C,W,H,zb,nn,cb,eb,np.ones((len(m['F']),3),bool),0.)
    hit=zb<1e8; n=nn/np.maximum(np.linalg.norm(nn,axis=2,keepdims=True),1e-9); back=n[...,2]<0; n=np.where(back[...,None],-n,n); d=np.array([-.42,.52,.74]); d/=np.linalg.norm(d); l=(n@d); t=st(-.05,.62,l)[...,None]; cl=cb[...,0]>0; r=st(.55,1.,1-n[...,2])[...,None]; 
    sk=SHADE+(SKIN-SHADE)*t; sk=sk*(1-.10*r); ct=CLOTH*(.62+.62*st(-.2,1.,l)[...,None])+.05*r; o=np.where(cl[...,None],ct,sk); o=np.where(back[...,None],o*.6,o)
    e=hit&(abs(cb[...,0])<.18/ (1 if True else 1)); o=np.where(e[...,None],o*.72,o)
    if line: z=np.where(hit,zb,zb[hit].max()+20 if hit.any() else 0); g=cv2.morphologyEx(z.astype(np.float32),cv2.MORPH_GRADIENT,np.ones((3,3))); o=np.where(((g>1.6)&hit)[...,None],o*.62,o)
    o=np.where(hit[...,None],o,BG); im=(np.clip(o,0,1)*255).astype(np.uint8); return cv2.resize(im,size,interpolation=cv2.INTER_AREA)
def plain(X,Q,sel):
    """largest small-scale bump (cm) of a region against its own smoothed surface: 0 = perfectly plain"""
    F=tris(X,Q); N=normals(X,F); ell=np.where(sel,1.1,0.); Y=fair(X,F,ell); return float(abs(((X-Y)*N).sum(1))[sel].max())
