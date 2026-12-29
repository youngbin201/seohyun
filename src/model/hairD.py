"""hair: smooth sheets that flow from a short parting and split into locks towards the tips (centimetres)"""
import hairA; from hairA import *
from scipy.ndimage import gaussian_filter1d as gf
hairA.SIL=SIL=P1([(120,10.0),(134,10.8),(140,10.8),(146,10.85),(148,10.75),(150,10.52),(152,10.1),(153,9.82),(154,9.45),(155,9.0),(156,8.42),(157,7.65),(158,6.65),(159,5.35),(159.5,4.4),(160,2.95),(160.3,.01)])
zfront,lift=hairA.zfront,hairA.lift
rng=np.random.default_rng(11)
NV=121
def resample(p,n=NV): l=frac(p); return np.stack([np.interp(np.linspace(0,l[-1],n),l,p[:,k]) for k in range(3)],1)
def dense(c,n=NV,sig=9):
    """smooth line through a few points, even arc length"""
    c=np.array(c,float); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1)**.7)]; p=(CS if len(c)<6 else PC)(t,c)(np.linspace(0,t[-1],600)); p=gf(p,sig,axis=0,mode='nearest'); p[0],p[-1]=c[0],c[-1]; return resample(p,n)
root=lambda z:np.array([0,float(lift(0.,z)),z])
def domed(xz,rest):
    """points given in the top view, lifted on the dome, followed by free points"""
    q=[(x,float(lift(x,z)),z) for x,z in xz]; return dense(q+list(rest))
def front(c,z0,drape=None):
    """traced (x,y) line on the front of the envelope, joined smoothly to its root on the parting"""
    c=np.array(c,float); m=sp1(c,160); z=zfront(m[:,0],m[:,1]); P=np.c_[m,z]; r=root(z0); k=26; f=np.linspace(0,1,k,endpoint=False)[:,None]; q=r[[0,2]]+(P[0,[0,2]]-r[[0,2]])*f; y=lift(q[:,0],q[:,1])+(P[0,1]-lift(P[0,0],P[0,2]))*f[:,0]; P=np.r_[np.c_[q[:,0],y,q[:,1]],P]; P=resample(P,400); L=frac(P)[-1]; s=gf(P,1.5/L*400,axis=0,mode='nearest'); s2=2*P[0]-P[1:120][::-1]; s=gf(np.r_[s2,P],1.4/L*400,axis=0,mode='nearest')[119:]; w=st(150,154,P[:,1])[:,None]; s=P+(s-P)*w; dm=lift(s[:,0],s[:,2]); up=st(154.5,156.5,s[:,1]); s[:,1]+=(np.minimum(dm,160.3)-s[:,1])*up*st(0,1,1)*.85; s[0]=r
    if drape is not None: s=drape(s)
    e=s[-1].copy(); s=gf(s,3,axis=0,mode='nearest'); s[0],s[-1]=r,e; return resample(s)
class Surf:
    """smooth surface through guide lines; u across (0..1), v along (0 root .. 1 tip)"""
    def __init__(s,guides,us=None,nu=181):
        G=np.stack(guides)
        if us is None: d=np.linalg.norm(np.diff(G[:,30:100],axis=0),axis=2).mean(1); us=np.r_[0,np.cumsum(d)]; us=us/us[-1]
        s.us=np.array(us,float); w=np.linspace(0,1,nu); s.P=(CS if len(G)>3 else PC)(s.us,G,axis=0)(w)
        du=np.gradient(s.P,axis=0); dv=np.gradient(s.P,axis=1); N=np.cross(dv,du); l=np.linalg.norm(N,axis=2,keepdims=True); N=N/np.maximum(l,1e-9); o=outn(s.P.reshape(-1,3)).reshape(s.P.shape); N*=np.sign((N*o).sum(2).mean()); k=st(.10,.02,np.linspace(0,1,NV))[None,:,None]; N=N*(1-k)+np.array([0,.97,.2])*k; N=gf(gf(N,4,axis=0,mode='nearest'),2,axis=1,mode='nearest'); s.N=N/np.linalg.norm(N,axis=2,keepdims=True); s.nu=nu; s.len=np.linalg.norm(np.diff(s.P,axis=1),axis=2).sum(1).mean()
    def at(s,A,u,v):
        a=np.clip(u,0,1)*(s.nu-1); b=np.clip(v,0,1)*(NV-1); i=np.minimum(a.astype(int),s.nu-2); j=np.minimum(b.astype(int),NV-2); f=(a-i)[...,None]; g=(b-j)[...,None]; return A[i,j]*(1-f)*(1-g)+A[i+1,j]*f*(1-g)+A[i,j+1]*(1-f)*g+A[i+1,j+1]*f*g
    def p(s,u,v): return s.at(s.P,u,v)
    def n(s,u,v): q=s.at(s.N,u,v); return q/np.linalg.norm(q,axis=-1,keepdims=True)
AS=np.array([-1,-.62,0,.62,1.]); BS=np.array([.5,-.5])
DB=((0,.52,.73,1),(0,.36,.80,1)); DS=((0,.25,.42,.56,.74,1),(0,.25,.55,.80,.905,1)); DF=((0,.55,1),(0,.68,1))
class Lock:
    """one lock of a sheet: closed strip between the borders u0,u1 that narrows to a tip at ut.  grid n_ x m (5 outside, 2 inside)"""
    def __init__(s,S,u0,u1,ut,v1=1.,v0=0.,vs=(.75,.75),h=.3,out=0.,th=.22,rows=24,pw=2.8,name='',tone=0.,over=0.,top=.25,dist=DB,base=0.,edge=0.,lap=0.):
        v=np.interp(np.linspace(0,1,rows),dist[0],dist[1])*(v1-v0)+v0; w0,w1=[np.clip((v-a)/(v1-a),0,1)**pw for a in vs]; wd=np.linalg.norm(S.p(np.full(rows,u1),v)-S.p(np.full(rows,u0),v),axis=1); ov=np.minimum(lap/np.maximum(wd,.05),.35)*(u1-u0)+over; a0=0. if u0<1e-6 else 1.; a1=0. if u1>1-1e-6 else 1.; uL=(u0-ov*a0*(1-w0))+(ut-u0)*w0; uR=(u1+ov*a1*(1-w1))+(ut-u1)*w1; A=(AS+1)/2; U=uL[:,None]+(uR-uL)[:,None]*A; V=np.repeat(v[:,None],5,1); P,N=S.p(U,V),S.n(U,V); W=np.linalg.norm(P[:,-1]-P[:,0],axis=1)/2; o=st(min(vs)-.35,min(vs)+.10,v); r=st(0,.12,v-v0); hh=np.minimum(h*(top+(1-top)*o)*r,.45*W+.004); dip=np.minimum(.09*o,.2*W)[:,None]*np.abs(AS)[None]**5-np.clip(edge,-.3*W-.01,.3*W+.01)[:,None]*(np.abs(AS)[None]**3*(edge<0)+(edge>0))*r[:,None]; O=base*r+out*o
        X=P+N*(O[:,None]+hh[:,None]*(1-np.abs(AS)[None]**2.2)-dip)[...,None]; UB=uL[:,None]+(uR-uL)[:,None]*((BS+1)/2); VB=np.repeat(v[:,None],2,1); PQ,NB=S.p(UB,VB),S.n(UB,VB); t=np.minimum(th*(.5+.5*o),.6*W+.03); XB=PQ+NB*(O-t)[:,None,None]
        s.grid(np.concatenate([X,XB],1),np.concatenate([N,NB],1),np.r_[AS,BS],[0,0,0,0,0,1,1],v,W,o,X[:,2],name,tone)
    def grid(s,X,N,a,back,v,W,o,C,name,tone):
        n,m=X.shape[:2]; s.n_,s.m=n,m; s.P=X.reshape(-1,3); i=np.arange(n-1)[:,None]*m; j=np.arange(m)[None]; k=(j+1)%m; s.Q=np.stack([i+j,i+j+m,i+k+m,i+k],-1).reshape(-1,4); s.Ns=N.reshape(-1,3); fn=np.cross(s.P[s.Q[:,2]]-s.P[s.Q[:,0]],s.P[s.Q[:,3]]-s.P[s.Q[:,1]]); oq=np.tile(np.arange(m),(n-1)); g=(fn*s.Ns[s.Q[:,0]]).sum(1)[oq<(4 if m==7 else 2)].sum(); s.Q=s.Q if g>0 else s.Q[:,::-1]; s.a=np.tile(a,n); s.back=np.tile(back,n); s.v=np.repeat(v,m); s.W=np.repeat(W,m); s.o=np.repeat(o,m); s.C=C; l=frac(C); s.L=np.repeat(l,m); s.len=l[-1]; s.name,s.tone=name,tone; s.seed=rng.random(); return s
def strand(S,u0,u1,w,va,vb,o,name,n=20,tone=.12):
    """thin flat strand lying on a sheet"""
    v=np.linspace(va,vb,n); f=np.linspace(0,1,n); c=u0+(u1-u0)*st(0,1.,f); W0=w*np.minimum(1,np.minimum(f/.30+.05,(1-f)/.42+.02))**.75; U=np.stack([c-W0,c,c+W0],1); V=np.repeat(v[:,None],3,1); P,N=S.p(U,V),S.n(U,V); W=np.linalg.norm(P[:,2]-P[:,0],axis=1)/2; r=np.minimum(1,np.minimum(f/.22,(1-f)/.12+.3)); X=P+N*((o*r-.10*(1-r))[:,None]+np.stack([-.10+0*W,np.minimum(W*.55,.16),-.10+0*W],1))[...,None]; return Lock.__new__(Lock).grid(X,N,[-1,0,1.],[0,0,0],v,W,np.ones(n),X[:,1],name,tone)
def tube(p,r,n,name):
    q=dense(p,n) if len(p)<50 else resample(np.asarray(p),n); t=np.gradient(q,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); o=outn(q); a=np.cross(t,o); a/=np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-9); b=np.cross(a,t); f=np.linspace(0,1,n); w=r*np.minimum(1,np.minimum(f/.2+.25,(1-f)/.3+.12)); X=np.stack([q+a*w[:,None],q+b*w[:,None]*.9,q-a*w[:,None]],1); return Lock.__new__(Lock).grid(X,np.repeat(o[:,None],3,1),[-1,0,1.],[0,0,0],f,w,np.ones(n),q,name,0.)
def borders(w): w=np.array(w,float); return np.r_[0,np.cumsum(w)/w.sum()]
# ------------------------------------------------------------ back sheet: guide lines of one side, from the ear to the middle
G0=domed([(0,1.9),(2.8,2.9),(5.6,3.2),(7.8,2.9)],[(9.3,152.2,2.2),(10.0,150.0,1.5),(10.35,148.2,.6),(10.5,146.6,-.7),(10.55,145.2,-2.0),(10.55,143.7,-3.3),(10.52,142.2,-4.3),(10.45,140.3,-5.3),(10.1,138,-5.8),(9.9,134.8,-7.1),(9.6,131,-8.7),(9.25,127,-10.2),(8.8,121,-11.6),(8.2,114,-12.0),(7.2,107.2,-11.6)])
G1=domed([(0,1.2),(3.1,1.7),(6.2,1.4),(8.5,.6)],[(9.95,152.4,-.7),(10.55,150,-1.6),(10.8,147.5,-2.8),(10.87,145,-4.1),(10.87,142.5,-5.4),(10.85,140,-6.5),(10.8,136.5,-7.8),(10.65,133,-9.1),(10.35,129,-10.7),(10.0,125,-12.0),(9.6,119,-13.0),(8.9,112,-13.1),(7.9,105.2,-12.6)])
G2=domed([(0,0),(3.0,-.8),(6.0,-3.0),(7.9,-5.4)],[(8.95,151.5,-7.6),(9.25,147,-8.8),(9.2,142.5,-9.6),(9.0,138,-10.6),(8.75,133.5,-12.0),(8.45,129,-13.4),(8.1,124,-14.4),(7.6,118,-15.0),(6.9,110,-14.9),(6.0,103.6,-14.2)])
G3=domed([(0,-1.0),(1.6,-2.8),(3.2,-5.6),(4.5,-8.4)],[(5.2,152.5,-11.0),(5.35,147.5,-12.1),(5.25,142.5,-12.3),(5.1,138,-12.7),(5.0,133.5,-13.8),(4.8,129,-15.0),(4.6,124,-15.8),(4.3,118,-16.2),(3.8,110,-15.9),(3.2,103.0,-15.1)])
G4=domed([(0,-2.0),(0,-4.0),(0,-6.6),(0,-9.3)],[(0,152.8,-12.1),(0,147.5,-13.0),(0,142.5,-13.0),(0,138,-13.3),(0,133.5,-14.4),(0,129,-15.6),(0,124,-16.4),(0,118,-16.7),(0,110,-16.3),(0,102.6,-15.4)])
GF=domed([(0,2.4),(2.6,4.2),(5.1,5.2),(7.0,5.4)],[(8.1,152.2,5.0),(8.4,150.2,4.6),(8.6,148.5,3.9),(8.95,147.0,2.75),(9.65,145.7,1.1),(10.08,144.2,-1.0),(10.12,142.6,-2.7),(10.06,140.6,-4.0),(9.9,138,-5.1),(9.7,134.8,-6.4),(9.4,131,-8.0),(9.05,127,-9.5),(8.6,121,-10.9),(8.0,114,-11.3),(7.0,107.8,-11.0)])
def back_surf(): g=[GF,G0,G1,G2,G3,G4]; return Surf([q*[-1,1,1] for q in g]+g[-2::-1])
# ------------------------------------------------------------ side locks: temple, past the cheek, over the chest
ZI=PC([117,119.5,121,122,124,126,128,130,134,138,142,145,147,149,152],[16.0,14.6,13.0,11.8,9.3,7.55,6.6,6.2,6.12,6.3,6.55,6.85,7.05,7.25,7.5]); ZO=PC([117,119.5,121,122,124,126,128,130,134,138,142,145,147,149,152],[15.1,13.6,11.95,10.6,8.0,6.25,5.2,4.55,4.05,3.95,4.05,4.3,4.5,4.65,4.7]); RD=PC([117,120,124,130,136,142,146,150,153,156,158,159.5],[.25,.35,.8,1.5,1.9,1.9,1.9,1.8,1.6,1.1,.6,.1]); RX=PC([117,122,128,134,140,146,150,154,157,160],[.35,.35,.40,.45,.45,.38,.25,.02,-.02,0.])
def side_surf(g,sg):
    def dr(z): 
        def f(P): P=P.copy(); w=st(153.5,150.5,P[:,1]); P[:,2]+=(z(np.clip(P[:,1],117,152))-P[:,2])*w; return P
        return f
    inn=front(np.array(g['inner'])-[sg*.13,0],4.3,dr(ZI)); o=np.array(g['outer'],float); o=np.r_[[(o[4,0]-.62*sg*-1*0-.0,o[4,1])],o[5:]] if 0 else o[3:]; out=front(o,2.5,dr(ZO)); out[:,0]-=sg*PC([117,128,131,136,141,144,150,153,158],[.40,.40,.42,.24,.26 if sg>0 else .33,.40 if sg>0 else .35,.40,.40,.0])(np.clip(out[:,1],117,158))*st(0,.12,np.linspace(0,1,NV)); inn[:,0]+=sg*PC([117,124,129,132,135,140],[.30,.34,.46,.36,.02,0.])(np.clip(inn[:,1],117,140)); mid=.5*(inn+out); mid=mid+outn(mid)*np.interp(np.linspace(0,1,NV),[0,.1,.35,1],[0,.05,.25,.30])[:,None]; r=out.copy(); y=out[:,1]; r[:,2]-=RD(np.clip(y,117,159.5)); r[:,0]-=sg*RX(np.clip(y,117,160)); up=st(152,155,y); r[:,1]+=(np.minimum(lift(r[:,0],r[:,2]),160.25)-r[:,1])*up*.9; r[0]=root(1.6); r=resample(gf(r,2,axis=0,mode='nearest')); turn=.5*(out+r)+outn(.5*(out+r))*np.interp(np.linspace(0,1,NV),[0,.1,.35,1],[0,.03,.16,.2])[:,None]; return Surf([inn,mid,out,turn,r],us=[0,.42,.76,.89,1.])
def wide(c,sg):
    c=np.array(c,float); f=np.interp(np.arange(len(c)),[0,4,8,len(c)-1],[0,.45,.95,.25]); c[:,0]+=sg*f; return c
def under(P,u): P=P.copy(); P[:,2]-=np.interp(np.linspace(0,1,NV),[0,.35,.6,1],[0,.35,.9,.7])*u**2; return P
def uof(S,x,v=1.,lo=0.,hi=1.): q=np.linspace(lo,hi,400); return q[np.argmin(abs(S.p(q,np.full(400,v))[:,0]-x))]
T_=lambda *a:np.array([(x,y) for y,x in a],float)
FE=[(T_((150,-3.36),(149,-3.26),(148,-3.16),(147,-2.98),(146,-2.72),(145.2,-2.35),(144.6,-1.93),(144.25,-1.60),(144.02,-1.20)),T_((150,-3.02),(149,-2.92),(148,-2.82),(147,-2.70),(146,-2.50),(145.2,-2.14),(144.6,-1.75),(144.25,-1.42),(144.0,-1.16)),.03),
    (T_((150,-3.02),(149,-2.92),(148,-2.82),(147,-2.62),(146,-2.38),(145.2,-2.02),(144.6,-1.62),(144.25,-1.34),(143.98,-1.11)),T_((150,-2.2),(149,-2.12),(148,-2.05),(147.2,-1.98),(146.5,-1.90),(145.7,-1.72),(144.9,-1.50),(144.4,-1.30),(143.96,-1.09)),.10),
    (T_((150,-2.2),(149,-2.12),(148,-2.05),(147.2,-1.97),(146.6,-1.76),(145.8,-1.45),(145.0,-1.12),(144.5,-.90),(144.3,-.72),(144.2,-.45),(144.14,-.06)),T_((150,-1.2),(149,-1.1),(148,-1.0),(147,-.95),(146,-.88),(145.6,-.76),(145,-.50),(144.6,-.28),(144.3,-.06),(144.12,.04)),.04),
    (T_((150,-1.2),(149,-1.1),(148,-1.0),(147,-.95),(146.2,-.84),(145.6,-.66),(145,-.34),(144.6,-.05),(144.3,.22),(144.16,.38)),T_((150,.05),(149,.10),(148,.15),(147,.22),(146.3,.30),(145.2,.42),(144.6,.50),(144.3,.55),(144.14,.57)),.12),
    (T_((150,.05),(149,.10),(148,.15),(147,.24),(146.3,.33),(145.2,.50),(144.6,.60),(144.24,.66)),T_((150,2.05),(149,2.03),(148,2.0),(147,1.95),(146,1.88),(145.4,1.76),(145,1.64),(144.6,1.45),(144.4,1.28),(144.28,1.06)),.06),
    (T_((150,2.05),(149,2.05),(148,2.04),(147,2.02),(146,1.98),(145.6,1.90),(145,1.76),(144.6,1.58),(144.35,1.42),(144.20,1.32)),T_((150,2.66),(149,2.63),(148,2.57),(147,2.50),(146,2.36),(145.2,2.14),(144.7,1.86),(144.4,1.64),(144.25,1.42),(144.18,1.34)),.02)]
OPEN=[145.2,147.3,145.2,146.3,145.5]   # heights below which skin shows between two fringe locks
def pull(P):
    """the fringe hugs the forehead: seen from the side its bow ends a little before the tip of the nose (the shadow pass undoes this, see uFar in shading.js)"""
    P=P.copy(); t=np.clip((156-P[:,1])/12,0,1); P[:,2]-=.80*(1-(1-t)**2); return P
def tipped(S,rows):
    """row positions along a fringe lock: every .06 cm at the very tip, even steps from there to the parting"""
    L=S.len; g=.06*1.30**np.arange(rows-1); a,b=.06,9.
    for _ in range(50): m=.5*(a+b); a,b=(m,b) if np.minimum(g,m).sum()<L else (a,m)
    d=np.r_[0,np.cumsum(np.minimum(g,b))]; d*=L/d[-1]
    return (np.linspace(0,1,rows),1-d[::-1]/L)
def fringe_locks():
    a,b=[np.array(CB[i],float) for i in (0,-1)]; at=lambda c,y:np.interp(-np.asarray(y,float),-c[:,1],c[:,0]); ty=np.array([157.9,156.6,155.2,153.6,152.0]); o=[]
    def full(E): x=E[0,0]; f=(x-at(a,150.))/(at(b,150.)-at(a,150.)); return np.r_[np.c_[at(a,ty)+(at(b,ty)-at(a,ty))*f,ty],E]
    for i,(E0,E1,out) in enumerate(FE):
        A,B=full(E0),full(E1); rim=lambda sg:(i==0 and sg<0) or (i==5 and sg>0); gap=lambda sg:OPEN[i-1 if sg<0 else i]; ov=lambda q,sg:q+np.c_[sg*((-.04 if sg<0 else -.10)*st(144.1,145.0,q[:,1])+(.27 if sg<0 else .33)*st(151.2,153.2,q[:,1]) if rim(sg) else .11*st(gap(sg),gap(sg)+.9,q[:,1])),0*q[:,1]]; A,B=ov(A,-1),ov(B,1); k=[sp1(q,60) for q in (A,B)]; S_=Surf([front(k[0],3.8,pull),front(.5*(k[0]+k[1]),3.8,pull),front(k[1],3.8,pull)],us=[0,.5,1.]); o.append((S_,out))
    return o
def build_hair(parts=('back','inner','side','sbang','bang','acc','fly')):
    C=[]; SB=back_surf(); L_=dict(back=SB)
    def add(*a,**k): C.append(Lock(*a,**k)); return C[-1]
    if 'back' in parts:
        ws=[.62,1.05,.9,1.45,1.05,1.65,.85,1.5,1.1,1.5,.9,1.1,.68]; b=borders(ws)
        for i in range(len(ws)):
            e=abs(b[i]+b[i+1]-1); rng.random(); ln=(.95,.99,.915,1.,.955,.985,.90,1.,.94,.985,.92,.995,.945)[i]; k=.5+.42*rng.uniform(-1,1); add(SB,b[i],b[i+1],b[i]+(b[i+1]-b[i])*k,v1=ln,edge=(.05,-.09)[i%2],lap=(.10,.30)[i%2],vs=(.70+.10*rng.random(),.70+.10*rng.random()),h=.36,out=(.14,-.05,.20,.0)[i%4],rows=46,name='back',top=.22)
    if 'inner' in parts:
        q=[]
        for x0,z0,x1,z1,x2,z2 in ((9.0,-3.6,9.1,-7.0,7.6,-10.6),(8.2,-7.4,7.9,-9.6,6.9,-12.9),(4.6,-10.3,4.5,-11.4,4.1,-14.3),(0,-11.3,0,-12.0,0,-14.9)): q.append(dense([(x0*.93,150.5,z0+.2),(x0,146.5,z0),(x0*1.0,142.5,z0-.2),(x1,137,z1),(.55*x1+.45*x2,128,.45*z1+.55*z2),(x2,118,z2),(x2*.92,109.5,z2+.3)]))
        SI=Surf([p*[-1,1,1] for p in q]+q[-2::-1]); L_['inner']=SI; ws=[1,1.35,.9,1.45,1.0,1.3,.95]; b=borders(ws)
        for i in range(len(ws)): add(SI,b[i],b[i+1],.5*(b[i]+b[i+1]),v1=1-.05*rng.random(),vs=(.7,.7),h=.24,out=(.08,-.04)[i%2],rows=14,name='inner',tone=-1.,over=.006,top=.6,dist=((0,1),(0,1)))
    if 'side' in parts:
        for g,sg in ((SLL,-1),(SLR,1)):
            S_=side_surf(g,sg); L_['side'+str(sg)]=S_; ws=[.8,1.35,.6,1.2,1.0] if sg<0 else [.95,.65,1.4,.85,1.1]; b=borders(ws); nm='sideL' if sg>0 else 'sideR'
            for i in range(len(ws)):
                f=i/(len(ws)-1); ln=(1.,.988,.996,.980,.968)[i]; ut=b[i]+(b[i+1]-b[i])*(.40+.2*rng.random()); add(S_,b[i],b[i+1],ut,v1=ln,vs=(.885+.02*rng.random(),.885+.02*rng.random()),h=.32,out=(.12,.0,.16,-.02)[i%4],rows=36,pw=2.0,name=nm,base=.18,edge=(.04,-.08)[i%2],lap=(.05,.16)[i%2],dist=DS)
    if 'sbang' in parts:
        for g,sg in ((SBL,-1),(SBR,1)):
            us=[0,.35,.7,1.]; S_=Surf([under(front(lerpc(g['inner'],wide(g['outer'],sg),u),3.6),u) for u in us],us=us); L_['sbang'+str(sg)]=S_; nm='sbangL' if sg>0 else 'sbangR'
            if sg<0: b=borders([1.1,.8,1.2]); T=[.20,.5,.8]; vs=[(.90,.90)]*3; tv=[1.,.995,.99]
            else: b=borders([.42,1.35,1.4]); T=[.04,.45,.85]; vs=[(.90,.66),(.68,.90),(.90,.92)]; tv=[1.,.985,.99]
            for i in range(3): add(S_,b[i],b[i+1],T[i],v1=tv[i],vs=vs[i],h=.24,out=(.04,.12,.02)[i],rows=22,pw=1.6 if sg>0 and i<2 else 2.6,name=nm,base=.02,edge=(-.07,.04,-.07)[i],lap=(.16,.06,.16)[i],dist=DF)
    if 'bang' in parts:
        S_=Surf([front(c,3.8,pull) for c in CB]); L_['bang']=S_; b=np.r_[0,S_.us[1:-1],1]; T=[-1.22,-.10,.52,1.12,1.50]; vs=[(.72,.80),(.80,.86),(.86,.86),(.86,.83),(.83,.70)]; tv=[1.,1.,.995,1.,.99]
        for i,(F_,ou) in enumerate(fringe_locks()): add(F_,0.,1.,.5,v1=1.,vs=(.998,.998),h=(.16,.22,.26,.24,.28,.16)[i],out=ou,rows=34,pw=1.,name='bang',base=.20,edge=(-.03,.03,-.03,.03,-.03,.03)[i],dist=tipped(F_,34))
    if 'acc' in parts:
        for S_,u0,u1,w,va,vb,o,nm in [(SB,.055,.085,.010,.30,.95,.12,'back'),(SB,.215,.175,.009,.36,.99,.12,'back'),(SB,.345,.385,.011,.32,.93,.12,'back'),(SB,.47,.44,.008,.40,.97,.12,'back'),(SB,.61,.645,.011,.34,.95,.12,'back'),(SB,.745,.71,.009,.38,.99,.12,'back'),(SB,.885,.915,.011,.31,.93,.12,'back'),
            (L_['side-1'],.16,.32,.040,.22,1.,.30,'sideR'),(L_['side-1'],.64,.52,.035,.30,.985,.30,'sideR'),(L_['side1'],.30,.18,.040,.24,1.,.30,'sideL'),(L_['side1'],.66,.56,.035,.32,.98,.30,'sideL'),(L_['sbang-1'],.42,.24,.06,.40,.97,.12,'sbangR')]: C.append(strand(S_,u0,u1,w,va,vb,o,nm))
    if 'fly' in parts:
        for c,z0,sg,nm in [([(-10.1,131),(-10.3,127),(-10.4,124.8),(-10.2,123.6),(-10.4,121.8),(-10.0,120.7),(-9.2,120.25)],ZO,-1,'sideR'),([(9.3,126),(9.7,124),(9.85,122.3),(9.6,121),(8.9,120.3)],ZO,1,'sideL'),([(-6.5,131),(-6.6,129),(-6.9,126.5),(-7.4,125),(-8,123.8)],ZI,-1,'sideR'),([(5.85,131),(5.9,129),(6.2,127.5),(7,125.8),(7.5,124.7),(7.5,123),(7.2,122.2),(6.1,122)],ZI,1,'sideL')]: m=sp1(np.array(c,float),80); C.append(tube(np.c_[m,z0(np.clip(m[:,1],117,152))+.35],.055,30,nm))
        for p,r in [([(-3.4,159.75,1.6),(-2.6,160.45,1.9),(-1.6,160.62,2.2),(-.5,160.25,2.4)],.055),([(.35,160.2,2.0),(.9,160.85,2.1),(1.7,161.02,2.2),(2.9,160.62,2.4),(4.4,159.35,2.8)],.06),([(-8.9,155.0,-1.0),(-10.6,152.8,-1.0),(-11.8,149.6,-1.3),(-12.35,146,-1.9),(-12.42,143,-2.4),(-12.1,140.9,-3.0),(-10.9,139.7,-4.6)],.10),([(9.6,153.4,-1.2),(10.75,150,-1.4),(11.5,146,-2.1),(11.82,142.5,-2.9),(11.55,140.2,-3.7),(10.6,138.2,-5.4)],.085),([(-10.3,151.2,-1.8),(-11.05,148,-2.7),(-11.25,144,-4.2),(-11.22,139,-6.6),(-11.35,133.8,-8.6),(-11.0,128,-10.7)],.07),([(10.35,151.0,-1.8),(11.0,147.6,-2.8),(11.28,143,-4.7),(11.2,138.4,-6.9),(11.5,134,-8.4),(11.2,129,-10.4)],.065)]: C.append(tube(np.array(p,float),r,30,'fly'))
    for c in C: c.P=outline(c.P); c.C=outline(c.C)
    return C,L_
def scalp(P):
    """where the skin is covered by hair roots (0..1)"""
    x,y,z=abs(P[:,0]),P[:,1],P[:,2]; line=np.interp(x,[0,3.4,5.0,6.2,7.0,7.8,8.6],[154.0,154.0,152.6,150.8,149.4,148.4,147.6]); f=st(-.35,.35,y-line); b=st(1.6,.2,z)*st(146.4,147.4,y); k=st(-3.4,-4.6,z)*st(136.0,139.5,y); return np.maximum(f,np.maximum(b,k))
DL=PC([110,134,138,142,146,148,150,151,152,153,154,155,156,157,158,159,160,161],[-.15,-.15,.03,.08,.08,.06,.15,.28,.36,.40,.42,.5,.5,.5,.48,.40,.2,.1]); DR=PC([110,134,136,140,142,144,148,150,152,153,154,155,156,157,158,159,160,161],[0,0,-.12,-.2,0,.12,.12,.06,.08,.15,.2,.17,.1,.12,.15,.15,0,0])
def outline(P):
    P=P.copy(); x,y=P[:,0],np.clip(P[:,1],110,161); w=st(.45,1.,abs(x)/SIL(np.clip(y,120,160.25))); P[:,0]+=np.where(x<0,-DL(y),DR(y))*w; return P
def tris(c): return np.r_[c.Q[:,[0,1,2]],c.Q[:,[0,2,3]]]
OUTER,INNER=np.array([66.,52,49]),np.array([74.,66,84])
def coloured(C):
    o=[]
    for c in C:
        e=abs(c.a); bk=c.back>.5; k=1-.42*np.where(bk,0,e**4*(.35+.65*c.o))*(c.m==7); y,x=c.P[:,1],c.P[:,0]; ink=INNER+(np.array([44.,34,35])-INNER)*st(7.2,9.0,abs(x))[:,None]; base=np.where((bk|(c.tone<-.9))[:,None],ink,OUTER); g=st(156.0,159.3,y)*np.exp(-(x/4.2)**2)*(~bk); base=base+(np.array([128.,103,94])-base)*(g*.85)[:,None]; N=c.Ns*.6+.4*normals(c.P,tris(c)); N/=np.linalg.norm(N,axis=1,keepdims=True); o.append(dict(V=c.P,F=c.Q,N=N,color=base*(1+.25*max(c.tone,0.))*k[:,None]/255))
    return o
if __name__=='__main__':
    import prev,rast,sys; from rast import sheet; C,L_=build_hair(); pickle.dump(C,open('hair2.pkl','wb')); o=prev.ms(); hd=o[0]; hd['color']=hd['color']+(np.array([.21,.165,.155])-hd['color'])*scalp(hd['V'])[:,None]; hc=coloured(C); o+=hc
    print('locks',len(C),'tris',sum(2*len(c.Q) for c in C)); w,h=900,1100; con,_=concept(); K=.121;GY=1350.;CX=354.9
    def cmp(cx,cy,span,name):
        a=prev.render(o,0,0,center=(cx,cy,0),span=span,size=(w,h),mode='flat',bg=(1,1,1)); s=h/span; M=np.float32([[1/(s*K),0,CX+(cx-(w/2)/s)/K],[0,1/(s*K),GY-(cy+span/2)/K]]); c=cv2.warpAffine(con,M,(w,h),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP); cv2.imwrite(S+name,np.hstack([c,a,(c*.5+a*.5).astype(np.uint8)]))
    cmp(0,146.5,31,'g1.png'); cmp(0,138,48,'g2.png')
    # outline against the concept (main mass, without loose strands)
    from mask import bgmask; m0=(con.max(2)<150).astype(np.uint8); m0=cv2.morphologyEx(m0,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); oo=[dict(q,color=np.zeros_like(q['V'])) for q in o[:1]+[z for z,c in zip(hc,C) if c.name!='fly' and c.n_*c.m!=16*3]]; W2,H2=1200,1200; sp=48.; im=prev.render(oo,0,0,center=(0,138,0),span=sp,size=(W2,H2),mode='flat',bg=(1,1,1))[...,1]<128; ks=H2/sp
    for y in (160,159.5,159,158,157,156,155,154,153,152,151,150,149,148,147,146,145,144,142,140,138,136,134.5):
        rw=m0[int(round(GY-y/K))]; r=np.where(rw)[0]; q=np.where(im[int(round((138+sp/2-y)*ks))])[0]; 
        if len(r) and len(q): print(y,'concept',((r[[0,-1]]+[0,1]-CX)*K).round(2),'mine',((q[[0,-1]]+[0,1]-W2/2)/ks).round(2),'diff',(((q[[0,-1]]+[0,1]-W2/2)/ks-(r[[0,-1]]+[0,1]-CX)*K)*[-1,1]).round(2))
    sheet([rast.render(o,a,e,center=(0,143 if i<6 else 134,-1),span=38 if i<6 else 66,size=(560,640),mode='clay',persp=.003) for i,(a,e) in enumerate(((30,0),(60,0),(90,0),(135,5),(180,0),(0,60),(-35,-10),(150,10)))],4,S+'g3.png')
