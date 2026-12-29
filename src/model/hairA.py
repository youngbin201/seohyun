"""hair: clumps between edge lines traced from the concept, laid on a hair envelope around the new skull (centimetres)"""
from eyes import *
P1=lambda t:PC(*np.array(sorted(t)).T)
SIL=P1([(120,10.0),(134,10.75),(140,10.75),(146,10.72),(148,10.6),(150,10.35),(152,9.98),(153,9.72),(154,9.38),(155,8.95),(156,8.4),(157,7.65),(158,6.7),(159,5.4),(159.5,4.5),(160,3.0),(160.3,.01)])
FR=P1([(120,9.9),(144,9.95),(146,10.25),(148,10.55),(150,10.75),(152,10.55),(153.7,10.05),(155,9.2),(156,8.45),(157.2,7.25),(158.4,5.5),(159.2,3.9),(159.8,2.0),(160.3,-1.0)])
BK=P1([(120,-12.5),(140,-12.6),(146,-12.85),(150,-12.9),(152.5,-12.45),(154.5,-11.5),(156,-10.4),(157.2,-9.2),(158.3,-7.7),(159.2,-5.9),(159.8,-4.3),(160.3,-1.4)])
ZC=-1.2; PF=1.85; PB=2.25; CROWN=np.array([0,159.62,2.2])
def zfront(x,y):
    a,f=SIL(y),FR(y); t=np.clip(abs(x)/a,0,1); zE=ZC+(f-ZC)*(1-t**PF)**(1/PF); r=9.22; zC=1+np.sqrt(np.maximum(r*r-np.minimum(abs(x),r)**2,.0)); w=st(150.5,145.3,y)*st(5.2,6.8,abs(x)); return zE+(zC-zE)*w
def lift(x,z):
    """height of the dome over a point of the top view"""
    x,z=np.broadcast_arrays(np.asarray(x,float),np.asarray(z,float)); lo=np.full(x.shape,146.); hi=np.full(x.shape,160.3)
    for _ in range(40):
        m=.5*(lo+hi); a=SIL(m); f=np.where(z>ZC,FR(m)-ZC,ZC-BK(m)); p=np.where(z>ZC,PF,PB); v=(abs(x)/a)**p+(abs(z-ZC)/np.maximum(f,1e-3))**p; lo=np.where(v<1,m,lo); hi=np.where(v<1,hi,m)
    return .5*(lo+hi)
def outn(p,yc=150.):
    """direction away from the head"""
    c=np.stack([0*p[:,0],np.clip(p[:,1],130,151.5),np.full(len(p),-1.2)],1); d=p-c; d[:,1]*=.9; d[p[:,1]<146,1]=0; return d/np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-9)
def fromfront(c,n,drape=None,root=True):
    """traced (x,y) line -> 3D line from the crown to the tip, n points"""
    c=np.array(c,float); m=sp1(c,60); z=zfront(m[:,0],m[:,1]); P=np.c_[m,z]
    if drape is not None: P=drape(P)
    if root:
        k=10; f=np.linspace(0,1,k,endpoint=False)[:,None]; q=CROWN[[0,2]]+(P[0,[0,2]]-CROWN[[0,2]])*f; y=lift(q[:,0],q[:,1]); y+= (P[0,1]-lift(P[0,0],P[0,2]))*f[:,0]; P=np.r_[np.c_[q[:,0],y,q[:,1]],P]
    t=frac(P); t/=t[-1]; u=np.linspace(0,1,n); return np.stack([np.interp(u,t,P[:,k]) for k in range(3)],1)
def smooth3(P,it=2):
    P=P.copy()
    for _ in range(it): P[1:-1]=.25*P[:-2]+.5*P[1:-1]+.25*P[2:]
    return P
class Clump:
    def __init__(s,L,R,h=.42,out=0.,over=.10,name='',layer=0,edge=.16,back=.5,tone=0.):
        n=len(L); s.name,s.layer,s.tone=name,layer,tone; M=.5*(L+R); D=R-L; w=np.linalg.norm(D,axis=1,keepdims=True)/2; D=D/np.maximum(2*w,1e-6)
        # keep the cross direction stable where the edges meet
        for i in range(1,n):
            if w[i,0]<.05: D[i]=D[i-1]
        for i in range(n-2,-1,-1):
            if w[i,0]<.05 and i<3: D[i]=D[i+1]
        N=outn(M); N-=D*(N*D).sum(1,keepdims=True); N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9); w=w*(1+over); v=np.linspace(0,1,n)[:,None]; hh=np.minimum(h,w*.75+.02); S_=[(-1,-edge),(-.55,None),(0,None),(.55,None),(1,-edge),(.5,-back),(-.5,-back)]; rows=[]
        for a,o in S_: rows.append(M+D*w*a+N*(out+(hh*(1-a*a)**.75-edge*abs(a)**4*np.minimum(1,w/.4) if o is None else (o*np.minimum(1,w/.5) if abs(a)==1 else o*hh))))
        R_=np.stack(rows,1); s.P=R_.reshape(-1,3); s.n,s.m=n,len(S_); s.M,s.D,s.N,s.w=M,D,N,w[:,0]; i=np.arange(n-1)[:,None]*s.m; j=np.arange(s.m)[None]; k=(j+1)%s.m; s.Q=np.stack([i+j,i+k,i+k+s.m,i+j+s.m],-1).reshape(-1,4)[:,::-1]; s.a=np.tile([x for x,_ in S_],n); s.v=np.repeat(frac(M),s.m); s.len=frac(M)[-1]
def patch(curves,n,drape=None,**kw):
    """curves: list of traced lines (left to right); neighbours share their line"""
    G=[fromfront(c,n,drape) for c in curves]; return G
# ---------------------------------------------------------------- traced lines (viewer's left = negative x)
CB=[[(-1.2,158.0),(-2.3,156.6),(-3.0,155.0),(-3.36,153.3),(-3.44,151.5),(-3.36,149.5),(-3.2,148),(-2.9,146.5),(-2.4,145.35),(-1.85,144.62),(-1.25,144.0)],
    [(-.8,158.1),(-1.45,156.3),(-1.85,154),(-2.02,151.5),(-2.05,149),(-1.95,147.2),(-1.72,145.9),(-1.45,144.8),(-1.22,144.05)],
    [(-.2,158.2),(-.4,156),(-.55,153.5),(-.62,151),(-.66,148.5),(-.62,146.6),(-.48,145.5),(-.2,144.6),(-.02,144.12)],
    [(.25,158.2),(.45,156),(.52,153.5),(.55,151),(.52,148.5),(.46,146.6),(.44,145.5),(.50,144.7),(.60,144.15)],
    [(.75,158.1),(1.35,156.3),(1.72,154),(1.88,151.5),(1.95,149),(1.92,147.2),(1.82,146),(1.62,145),(1.38,144.2)],
    [(1.2,158.0),(2.0,156.4),(2.42,154.8),(2.62,153),(2.70,151),(2.70,149),(2.62,147.2),(2.46,146),(2.22,145.15),(1.90,144.55),(1.46,144.12)]]
def tipto(c,p):
    """same line, but the end bends to another point"""
    c=np.array(c,float); m=sp1(c,40); f=np.linspace(0,1,40)[:,None]; w=st(.62,1.,f); return m+(np.array(p,float)-m[-1])*w
SBL=dict(inner=[(-1.0,157.9),(-2.2,156.6),(-3.0,154.9),(-3.48,152.9),(-4.15,151),(-4.95,149),(-5.5,147.6),(-6.1,146.35),(-6.55,145.6),(-6.95,144.9)],outer=[(-1.6,157.8),(-2.6,157.3),(-3.6,156.75),(-4.6,155.9),(-5.5,154.7),(-6.1,153.3),(-6.52,151.4),(-6.78,149.2),(-6.95,147),(-7.05,145.2),(-7.1,143.8)])
SBR=dict(inner=[(1.0,157.9),(1.9,156.4),(2.38,154.7),(2.62,152.9),(2.8,151.2),(3.2,149.7),(3.75,148.5),(4.35,147.4),(5.05,146.5),(5.8,145.85),(6.85,145.35)],outer=[(1.6,157.8),(2.4,157.4),(3.4,156.9),(4.5,155.8),(5.4,154.4),(6.02,152.5),(6.48,150.1),(6.78,147.8),(6.95,146),(7.0,144.6),(7.05,143.6)])
SLL=dict(inner=[(-1.8,157.8),(-2.8,157.3),(-3.8,156.75),(-4.8,155.8),(-5.65,154.6),(-6.2,153.2),(-6.6,151.4),(-6.85,149.2),(-6.98,147),(-7.02,145),(-7.02,142),(-6.95,140),(-6.8,137),(-6.7,134),(-6.8,131),(-7.0,128.5),(-7.4,126),(-7.85,124.2),(-8.15,122.7),(-8.02,121.3),(-7.6,120.4),(-6.95,119.9)],outer=[(-2.6,158.6),(-4.0,158.2),(-5.5,157.3),(-6.9,155.9),(-7.9,154.0),(-8.45,152),(-8.85,149),(-9.05,146),(-9.12,143),(-9.15,140),(-9.2,136),(-9.3,133),(-9.6,130),(-9.8,127),(-9.95,124.5),(-10.15,122.6),(-10.05,121.3),(-9.5,120.5),(-8.5,120.0),(-7.0,119.75)])
SLR=dict(inner=[(1.8,157.8),(2.6,157.4),(3.6,156.9),(4.7,155.8),(5.55,154.4),(6.12,152.5),(6.55,150.1),(6.82,147.8),(6.96,146),(6.97,144),(6.95,142),(6.88,140),(6.75,137),(6.45,134),(6.25,131),(6.35,129),(6.65,127),(7.2,125.2),(7.55,123.6),(7.62,122),(7.42,120.9),(7.0,120.2),(6.45,119.8)],outer=[(2.6,158.6),(4.0,158.2),(5.3,157.4),(6.6,156.1),(7.5,154.4),(8.1,152.3),(8.5,150),(8.8,147.5),(8.95,145),(9.0,142),(9.0,139),(9.0,136),(9.05,133),(9.0,131),(8.95,129),(9.0,127),(9.3,125),(9.6,123.2),(9.65,121.8),(9.35,120.7),(8.6,120.05),(6.6,119.75)])
def lerpc(a,b,u,n=60): A,B=sp1(a,n),sp1(b,n); return A+(B-A)*u
