"""strand sheet: 8 painted columns. R tone (0.5 = unchanged), G how the highlight breaks up, B depth of the drawn lines; plus a normal map from the same strokes"""
from tools import *; from texlib import save,height_to_normal; from scipy.ndimage import gaussian_filter,gaussian_filter1d as gf
from sculpt import st
W,H,NC=1024,1024,8; w=W//NC; rng=np.random.default_rng(21)
u=(np.arange(w)+.5)/w; t=(np.arange(H)+.5)/H; U,T=np.meshgrid(u,t)   # t: 0 root .. 1 tip, image row 0 = root
def stroke(c,wd,t0,t1,bow=0.,sharp=2.):
    """tapered line along the lock"""
    s=np.clip((T-t0)/(t1-t0),0,1); on=(T>t0)&(T<t1); x=c+bow*np.sin(np.pi*s); hw=wd*(np.sin(np.pi*np.clip(s,0.0,1))**.6); return np.exp(-np.abs((U-x)/np.maximum(hw,.004))**sharp)*on*st(0,.12,s)*st(1,.80,s)
def column(k):
    v=np.zeros((H,w)); ln=np.zeros((H,w)); e=np.abs(2*U-1)
    if k==NC-1: return -.10*e**3,.0*v,np.ones((H,w))*.8   # thin loose strands
    v-=.10*e**4                                             # lock rounds off towards its edges
    n=1+k%2; x=np.linspace(.18,.82,n+2)[1:-1]+rng.uniform(-.13,.13,n) if n>1 else np.array([rng.uniform(.3,.7)])
    for c in x:                                             # one or two long dark lines
        a=rng.uniform(.26,.44); t0=rng.uniform(.10,.30); t1=rng.uniform(.84,1.0); s=stroke(c,rng.uniform(.016,.028),t0,t1,rng.uniform(-.06,.06)); v-=a*s; ln=np.maximum(ln,s)
    for _ in range(rng.integers(2,4)): c=rng.uniform(.10,.90); s=stroke(c,rng.uniform(.007,.012),rng.uniform(.12,.45),rng.uniform(.78,1.0),rng.uniform(-.05,.05)); v-=rng.uniform(.08,.16)*s; ln=np.maximum(ln,s*.38)
    for _ in range(rng.integers(2,4)): c=rng.uniform(.12,.88); v+=rng.uniform(.08,.16)*stroke(c,rng.uniform(.05,.11),rng.uniform(-.1,.30),rng.uniform(.75,1.05),rng.uniform(-.06,.06),2.4)   # broad light streaks
    f=gf(rng.normal(size=w*2),1.6)[:w]; f/=f.std(); v+=.010*f[None]                                                                        # a breath of single hairs
    ed=np.minimum(U,1-U); v-=.18*np.exp(-(ed/.018)**2)*st(.10,.40,T); ln=np.maximum(ln,np.exp(-(ed/.018)**2)*.45*st(.10,.40,T))
    g=gf(rng.normal(size=w*2),4.5)[:w]; g=(g-g.min())/np.ptp(g); slots=np.ones(w)
    for _ in range(rng.integers(2,4)): c=rng.uniform(.1,.9); slots*=1-np.exp(-np.abs((u-c)/rng.uniform(.012,.030))**3)
    return v,ln,np.clip((.35+.65*g)*slots,0,1)[None]*np.ones((H,1))
R=np.zeros((H,W));L=np.zeros((H,W));G=np.zeros((H,W))
for k in range(NC): v,l,g=column(k); s=slice(k*w,(k+1)*w); R[:,s]=v; L[:,s]=l; G[:,s]=g
D='../../viewer/assets/'; save(D+'hair_strand.jpg',np.stack([np.clip(.5+R*.5,0,1),G,1-L],-1),88,True); hgt=gaussian_filter(R,(3,.8)); n=height_to_normal(hgt*.10,W/NC/3.4,H/40.); save(D+'hair_normal.jpg',cv2.resize(n,(512,1024),interpolation=cv2.INTER_AREA)*.5+.5,86,True)
import os; print([os.path.getsize(D+f)//1024 for f in ('hair_strand.jpg','hair_normal.jpg')],'KB'); cv2.imwrite(S+'hs.png',np.hstack([cv2.imread(D+'hair_strand.jpg'),np.dstack([(np.clip(.5+R*.5,0,1)*255).astype(np.uint8)]*3)]))
