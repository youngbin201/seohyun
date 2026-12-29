"""eyes, lashes, brows, crease, mouth and nose lines: 2D shapes traced from the concept, laid on the sculpted face. Colours are sRGB 0-255"""
from headB import *
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
sp1=lambda c,n,closed=False:(lambda t,a:CS(t/t[-1],a)(np.linspace(0,1,n)))(frac(np.array(c,float)),np.array(c,float))
IRIS=dict(cx=3.89,cy=144.86,r=1.39)
LASH_UP=[(2.02,144.70),(2.31,145.08),(2.62,145.31),(3.06,145.52),(3.48,145.63),(3.95,145.71),(4.37,145.77),(4.72,145.81),(5.08,145.83),(5.43,145.81),(5.83,145.74),(6.25,145.62),(6.60,145.46),(6.90,145.20)]
BAND=(0,.28,.36,.72,.80,1.); TAIL=(0,.14,.22,.48,.58,1.)
LASH_LO=[(2.02,144.68),(2.33,145.00),(2.62,145.17),(3.06,145.31),(3.48,145.37),(3.95,145.39),(4.40,145.37),(4.75,145.31),(5.05,145.24),(5.35,145.17),(5.65,145.11),(5.92,145.04),(6.10,144.95),(6.20,144.82)]
WEDGE=dict(inn=[(6.18,144.93),(6.25,144.70),(6.17,144.38),(6.01,144.06),(5.82,143.77)],out=[(6.94,145.22),(6.92,144.92),(6.69,144.52),(6.34,144.12),(5.84,143.74)])
SPIKES=[dict(a=(4.64,145.76),b=(5.00,145.79),t=(5.24,146.18),bend=(.05,-.05)),dict(a=(6.50,145.52),b=(6.91,145.17),t=(7.26,145.37),bend=(.02,-.05))]
CREASE=[(2.50,145.80),(3.00,146.00),(3.55,146.09),(4.15,146.12),(4.80,146.08)]
LOWLINE=[(3.22,143.27),(3.58,143.10),(4.03,143.015),(4.45,143.06),(4.80,143.17)]
TICKS=[((5.20,143.42),(5.42,143.28)),((5.49,143.66),(5.71,143.52))]
BROW=[(2.05,148.53),(2.7,148.57),(3.3,148.56),(3.9,148.50),(4.5,148.41),(5.1,148.28),(5.6,148.13),(6.1,147.95)]
class Face:
    """depth of the face from the front, lid lines, and bindings to the skin"""
    def __init__(s,H,X):
        s.H,s.X=H,X; F=H.F1; N=normals(X,F); s.N=N; k=(N[:,2]>.12)&(X[:,2]>2.5)&(X[:,1]>134.8)&(H.ear<.05); s.zf=LinearNDInterpolator(X[k][:,:2],X[k][:,2]); s.zn=NearestNDInterpolator(X[k][:,:2],X[k][:,2]); s.nf=NearestNDInterpolator(X[k][:,:2],N[k])
        a,b=H.lids if hasattr(H,'lids') else split_eye(H.X1,H.eyeL1); s.up,s.lo=a,b; l=H.eyeL1; p=X[l]; f=lambda x,y:np.stack([np.ones_like(x),x-4.2,(x-4.2)**2,y-144.4,(y-144.4)*(x-4.2),(y-144.4)**2],1); s.c=np.linalg.lstsq(f(p[:,0],p[:,1]),p[:,2],rcond=None)[0]; s.f=f; s.lidres=abs(f(p[:,0],p[:,1])@s.c-p[:,2]).max()
    def z(s,x,y): v=s.zf(x,y); return np.where(np.isnan(v),s.zn(x,y),v)
    def lid(s,x,y): return s.f(np.atleast_1d(np.asarray(x,float)),np.atleast_1d(np.asarray(y,float)))@s.c
    def skin(s,x,y):
        """skin or, over the opening, the smooth surface through the lids: whichever is further out"""
        return np.maximum(s.z(x,y),np.where(np.hypot((x-4.2)/2.6,(y-144.4)/1.7)<1.15,s.lid(x,y),-99))
def strip(rows):
    """rows: list of (n,3) curves -> grid mesh"""
    P=np.concatenate(rows); m,n=len(rows),len(rows[0]); i=np.arange(m-1)[:,None]*n+np.arange(n-1)[None]; i=i.ravel(); return P,np.stack([i,i+1,i+n+1,i+n],1)
def ribbon(fc,c,w,n,off=.045,z=None):
    p=sp1(c,n); t=np.gradient(p,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); q=np.stack([-t[:,1],t[:,0]],1); u=np.linspace(0,1,n); wd=w(u)[:,None]/2; a,b=p+q*wd,p-q*wd; z=z or fc.skin; return strip([np.c_[a,z(a[:,0],a[:,1])+off],np.c_[p,z(p[:,0],p[:,1])+off+.012],np.c_[b,z(b[:,0],b[:,1])+off]])
def build(fc):
    out={}; n=30
    up=sp1(LASH_UP,n); lo=sp1(LASH_LO,n); u=np.linspace(0,1,n); lift=.05+.14*st(.05,.5,u)+.05*st(.7,1,u)
    A=np.c_[up,fc.skin(up[:,0],up[:,1])+.025+.05*st(.6,1,u)]; mid=.5*(up+lo); M_=np.c_[mid,fc.skin(mid[:,0],mid[:,1])+.02+lift*.8]; B=np.c_[lo,fc.lid(lo[:,0],lo[:,1])+lift]; back=np.c_[lo+[0,.10],fc.lid(lo[:,0],lo[:,1]+.1)-.10]
    q2=lambda f:A*(1-f)*(1-2*f)+M_*4*f*(1-f)+B*f*(2*f-1); P,Q=strip([q2(f) for f in BAND]+[back])
    ink=np.array([7.,4,7]); grey=np.array([31.,25,28]); brown=np.array([62.,37,41]); inner=np.array([70.,45,52]); md=grey+(brown-grey)*st(.66,.97,u)[:,None]; md=md+(inner-md)*st(.22,.04,u)[:,None]; tail=np.array([48.,24,26]); e=np.tile(ink,(n,1)); e=e+(tail-e)*st(.10,.0,u)[:,None]; C=np.concatenate([e,e,md,md,e,e,e]); out['lash']=[(P,Q,C)]
    m=11; a=sp1(WEDGE['out'],m); b=sp1(WEDGE['inn'],m); v=np.linspace(0,1,m); za=lambda q,o:np.c_[q,fc.skin(q[:,0],q[:,1])+o]; tv=[(f+(t-f)*st(0,.4,v))[:,None] for f,t in zip(BAND,TAIL)]; R=[za(a+(b-a)*t,(.075+.05*np.sin(np.pi*t[:,0])+.06*t[:,0]*(1-v))*(1-.45*v)) for t in tv]; R=[r+(q2(f)[-1]-r[0])*st(.45,0,v)[:,None] for r,f in zip(R,BAND)]; P,Q=strip(R)
    edge=np.array([34.,14,20])+(np.array([110.,48,46])-np.array([34.,14,20]))*st(.70,1.,v)[:,None]; gl=np.array([44.,23,28])+(np.array([224.,140,130])-np.array([44.,23,28]))*st(.10,.72,v)[:,None]; inn=np.array([26.,16,20])+(np.array([92.,34,40])-np.array([26.,16,20]))*(.75*st(.30,.05,abs(v-.38))+.55*st(.8,1,v))[:,None]; j=st(.32,.0,v)[:,None]; edge,gl,inn=edge+(ink-edge)*j,gl+(brown-gl)*j,inn+(ink-inn)*j; C=np.concatenate([edge,edge,gl,gl,inn,inn]); out['lash'].append((P,Q,C)); dark=ink
    for s in SPIKES:
        k=7; w=np.linspace(0,1,k); a,b,t,be=[np.array(s[q],float) for q in ('a','b','t','bend')]; L=a+(t-a)*w[:,None]+be*(4*w*(1-w))[:,None]*.5; R=b+(t-b)*w[:,None]+be*(4*w*(1-w))[:,None]; M2=.5*(L+R); fl=.05+.22*w**1.5; P,Q=strip([np.c_[L,fc.skin(L[:,0],L[:,1])+fl],np.c_[M2,fc.skin(M2[:,0],M2[:,1])+fl+.05*(1-w)],np.c_[R,fc.skin(R[:,0],R[:,1])+fl]]); out['lash'].append((P,Q,np.tile(dark,(len(P),1))))
    tap=lambda a,b,w:(lambda u:w*np.minimum(1,np.minimum((u+.02)/a,(1.02-u)/b))**.7)
    P,Q=ribbon(fc,CREASE,tap(.3,.35,.095),14,.05); out['crease']=[(P,Q,np.tile([150.,97,84],(len(P),1)))]
    P,Q=ribbon(fc,LOWLINE,tap(.35,.35,.10),12,.09); out['low']=[(P,Q,np.tile([112.,80,84],(len(P),1)))]
    out['tick']=[(lambda PQ:(*PQ,np.tile([196.,116,104],(len(PQ[0]),1))))(ribbon(fc,[a,((a[0]+b[0])/2,(a[1]+b[1])/2+.01),b],tap(.4,.4,.085),5,.06)) for a,b in TICKS]
    P,Q=ribbon(fc,BROW,lambda u:.06+.125*st(0,.18,u)*st(1.05,.45,u),16,.03); out['brow']=[(P,Q,np.tile([62.,55,51],(len(P),1)))]
    return out
def iris_paint(n=512,side=1):
    """the concept's iris as a picture: nearly black upper half with a blue sheen, two warm brown lobes, soft dark rim. x to the viewer's right"""
    y,x=np.mgrid[1:-1:n*1j,-1:1:n*1j]; r=np.hypot(x,y); g=lambda cx,cy,rx,ry,p=2.:np.exp(-(np.hypot((x-cx)/rx,(y-cy)/ry))**p); col=lambda *c:np.array(c,float); mix=lambda C,c,a:C+(col(*c)-C)*np.clip(a,0,1)[...,None]
    C=col(62,43,50)*np.ones((n,n,1)); C=mix(C,(84,60,66),st(.05,-.7,y)); C=mix(C,(98,72,78),.95*g(.47,-.20,.36,.36)); C=mix(C,(92,67,73),.9*g(-.50,-.24,.32,.34)); C=mix(C,(112,84,92),.75*g(-.02,-.74,.56,.24))
    C=mix(C,(24,17,22),.92*g(-.03,.02,.17,.40,2.6)); C=mix(C,(34,23,29),.75*np.exp(-((np.abs((x+.02)*.74+(y+.12)*.67)/.085)**2))*st(.0,.2,x)*st(.8,.5,x)*st(.1,-.1,y))
    arch=.10+.16*np.abs(x)**1.5; C=mix(C,(17,12,18),st(arch-.12,arch+.20,y)); C=mix(C,(62,68,104),.85*g(-.20,.30,.34,.10,2.4)); C=mix(C,(44,48,76),.7*g(.12,.36,.20,.10)); C=mix(C,(12,9,14),st(.52,.72,y))
    e=.79+.075*st(.1,-.9,y); C=mix(C,(14,9,13),st(e,e+.13,r)); C=mix(C,(200,196,212),.95*g(.045,-.13,.062,.085,3.)); C=mix(C,(214,188,194),.72*np.exp(-(((x+.60)*.6-(y+.40)*.8)/.060)**2-(((x+.60)*.8+(y+.40)*.6)/.16)**2)); C=mix(C,(255,255,255),g(.03,-.69,.25,.175,7.)); C=mix(C,(206,190,200),.35*g(.03,-.69,.36,.27,3.)*(1-g(.03,-.69,.25,.175,7.)))
    return C,r
def lid_loop(n):
    a=sp1(EYE_UP,60); b=sp1(EYE_LO,60)[::-1]; q=np.r_[a,b[1:]]; t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; u=np.linspace(0,t[-1],n); return np.stack([np.interp(u,t,q[:,k]) for k in (0,1)],1)
def eyeball(fc,side=1,n=420):
    """dense coloured patch, only for previews in the software renderer"""
    q=lid_loop(n); c=np.array([4.2,144.35]); t=np.linspace(0,1,120)**.8; g=np.stack([c+(q-c)*(k*1.10) for k in t]); X_,Y_=g[...,0].ravel(),g[...,1].ravel(); z=fc.lid(X_,Y_)-.24-.10*(1-np.repeat(t,n)**2); w=np.array([228.,218,217])*np.ones((len(X_),1)); w=w+(np.array([236.,240,242])-w)*(st(3.3,2.4,X_)*st(144.4,143.4,Y_))[:,None]; w=w+(np.array([196.,180,186])-w)*(.75*st(-.42,.02,Y_-np.interp(X_,*np.array(LASH_LO).T)))[:,None]
    im,_=iris_paint(512); u=(X_-IRIS['cx'])/IRIS['r']*(1 if side>0 else -1); v=(Y_-IRIS['cy'])/IRIS['r']; r=np.hypot(u,v); px=np.clip(((u+1)/2*511),0,511); py=np.clip(((1-v)/2*511),0,511); s=np.stack([cv2.remap(im[...,k].astype(np.float32),px.astype(np.float32).reshape(-1,n),py.astype(np.float32).reshape(-1,n),cv2.INTER_LINEAR).ravel() for k in range(3)],1); a=st(1.0,.965,r)[:,None]; C=w*(1-a)+s*a; i=np.arange(119)[:,None]*n+np.arange(n-1)[None]; i=i.ravel(); return np.c_[X_*side,Y_,z],np.stack([i,i+1,i+n+1,i+n],1),C
def mouthline(X,H,n=33):  # drawn: ends (-1.59,138.97) and (1.63,138.94)
    c=[(-1.56,138.92),(-1.3,138.79),(-.92,138.715),(-.45,138.78),(0,138.81),(.45,138.78),(.92,138.715),(1.3,138.79),(1.56,138.92)]; return c
