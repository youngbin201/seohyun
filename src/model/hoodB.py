"""hoodie: fit over the body, folds, hood and cords"""
from hoodA import *
import scipy.sparse as sp
BT=cKDTree(BX)
def push(P,N,marg,k=6):
    """move points that are closer to the body than the margin outwards"""
    d,i=BT.query(P,k=k); w=1/(d+.15)**2; w/=w.sum(1,keepdims=True); c=(BX[i]*w[...,None]).sum(1); n=(BN[i]*w[...,None]).sum(1); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9); h=((P-c)*n).sum(1); e=np.maximum(marg-h,0)*(d[:,0]<6.); return P+n*e[:,None],e
def seg(P,A,Bp):
    """distance of 2D points to a polyline, and the position along it (0..1)"""
    A=np.array(A,float); best=np.full(len(P),1e9); at=np.zeros(len(P)); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(A,axis=0),axis=1))]; sd=np.zeros(len(P))
    for k in range(len(A)-1):
        a,b=A[k],A[k+1]; e=b-a; t=np.clip(((P-a)@e)/(e@e),0,1); q=a+t[:,None]*e; d=np.linalg.norm(P-q,axis=1); m=d<best; best=np.where(m,d,best); at=np.where(m,(l[k]+t*(l[k+1]-l[k]))/l[-1],at); c=(e[0]*(P[:,1]-a[1])-e[1]*(P[:,0]-a[0]))/np.linalg.norm(e); sd=np.where(m,np.sign(c)*d,sd)
    return best,at,sd
class Front:
    """depth map of a mesh seen from the front, carried on smoothly beyond its edge"""
    def __init__(s,V,F,r=.05,box=(-19,19,108,134),grow=60):
        import rast,cv2; from scipy.ndimage import distance_transform_edt as edt
        a,b,c=[V[F[:,k]] for k in range(3)]; F=F[(np.cross(b-a,c-a)[:,2]>0)&((a+b+c)[:,2]/3>-3.)]
        s.r,s.box=r,box; W,Hh=int((box[1]-box[0])/r),int((box[3]-box[2])/r); P=np.stack([(V[:,0]-box[0])/r,(box[3]-V[:,1])/r,-V[:,2]],1); zb=np.full((Hh,W),1e9); nn=np.zeros((Hh,W,3)); cb=np.zeros((Hh,W,3)); eb=np.zeros((Hh,W),np.uint8); rast._rast(P,F.astype(np.int64),np.zeros_like(V),np.zeros_like(V),W,Hh,zb,nn,cb,eb,np.ones((len(F),3),bool),0.); ok=zb<1e8; z=np.where(ok,-zb,0.)
        # smooth continuation: normalised blur of growing width
        out=z.copy(); w=ok.astype(np.float64)
        for sg in (4,8,16,32,64):
            a=cv2.GaussianBlur(z*w,(0,0),sg); b=cv2.GaussianBlur(w,(0,0),sg); m=(~ok)&(b>.02); out[m]=(a/np.maximum(b,1e-9))[m]; ok=ok|m; z=out; w=ok.astype(np.float64)
        s.z=out
    def __call__(s,p):
        from scipy.ndimage import map_coordinates as mc; p=np.atleast_2d(p); return mc(s.z,[(s.box[3]-p[:,1])/s.r-.5,(p[:,0]-s.box[0])/s.r-.5],order=1,mode='nearest')
class Form:
    """what thick cloth lying over the chest rests on: every horizontal slice of the torso pulled taut (convex hull), then hanging from its widest places; radius as a function of the direction round the trunk and the height"""
    def __init__(s,y0=94.,y1=126.,dy=.25,n=361,hang=True):
        import rast; from scipy.spatial import ConvexHull; from scipy.ndimage import gaussian_filter as gf
        s.y0,s.dy,s.n=y0,dy,n; P=BX; k=(B['wa']<.35)&(P[:,1]>y0-2)&(P[:,1]<y1+2)&(abs(P[:,0])<14.2); f=BF[k[BF].all(1)]; H_=int((y1-y0)/dy); R=np.zeros((H_,n)); s.th=np.linspace(-np.pi,np.pi,n)
        E=np.unique(np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1),axis=0); a,b=P[E[:,0]],P[E[:,1]]
        for i in range(H_):
            y=y0+(i+.5)*dy; m=(a[:,1]-y)*(b[:,1]-y)<=0; t=((y-a[m,1])/np.where(abs(b[m,1]-a[m,1])<1e-9,1e-9,b[m,1]-a[m,1])).clip(0,1); q=a[m]+(b[m]-a[m])*t[:,None]; q=np.c_[q[:,0],q[:,2]]; h=ConvexHull(q); 
            d=np.c_[np.sin(s.th),np.cos(s.th)]; den=d@h.equations[:,:2].T; r=np.where(den>1e-6,-h.equations[None,:,2]/np.maximum(den,1e-6),1e9).min(1); R[i]=r
        T=R.copy()
        for d in range(1,int(9/dy) if hang else 1): # hanging down from above (wide curve), and a little up from below
            c=(d*dy)**2; T[:-d]=np.maximum(T[:-d],R[d:]-c/20.); T[d:]=np.maximum(T[d:],R[:-d]-c/6.4)
        s.T=gf(T,(1.1/dy,3.0),mode=('nearest','wrap'))
    def __call__(s,X):
        from scipy.ndimage import map_coordinates as mc; t=np.arctan2(X[:,0],X[:,2]); return mc(s.T,[(X[:,1]-s.y0)/s.dy-.5,(t+np.pi)/(2*np.pi)*(s.n-1)],order=1,mode='nearest')
_wc={}
def hat(e,F,n=14):
    """smooth cover of a push distance: never less than asked for, without bumps"""
    k=len(e)
    if k not in _wc:
        E=np.unique(np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1),axis=0); A=sp.coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(k,k)).tocsr(); _wc[k]=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
    o=e.copy()
    for _ in range(n): o=np.maximum(e,.5*o+.5*(_wc[k]@o))
    for _ in range(3): o=.5*o+.5*(_wc[k]@o)
    return o
def fairn(X,F,ell,pin=()):
    """fairing that moves points only along the surface normal, so the mesh lines stay where they are"""
    N=normals(X,F); Y=fair(X,F,ell,pin=pin); return X+N*((Y-X)*N).sum(1)[:,None]
def fit():
    V,Q,t=cage(); V,Q,t=mirror(V,Q,t); M,Q1=cc(len(V),Q); M2,Q2=cc(M.shape[0],Q1); MM=(M2@M).tocsr(); X=MM@V; F=tris(X,Q2); mir=cKDTree(X).query(X*[-1,1,1])[1]; T1=np.tile(t,(4,1)); T2=np.tile(T1,(4,1))
    y=X[:,1]; x=abs(X[:,0]); arm=((X*np.c_[np.sign(X[:,0]+1e-9),np.ones((len(X),2))])-SH)@U; isl=np.zeros(len(X),bool); isl[Q2[T2[:,0]==4]]=True; slv=isl*st(0.,7.,arm); lo=1-slv
    marg=np.where(isl,.55,.7); marg=marg+(.35*st(100,92,y)+.35*st(120,110,y)*(X[:,2]>0)-.45*st(89,87,y))*lo-.2*st(40,42,arm)*slv
    e=np.sort(np.concatenate([Q2[:,[k,(k+1)%4]] for k in range(4)]),1); ue,ct=np.unique(e,axis=0,return_counts=True); edge=np.unique(ue[ct==1]); neck=np.zeros(len(X),bool); neck[edge]=True; neck&=(y>115)&~isl
    hem=np.zeros(len(X),bool); hem[edge]=True; hem&=(y<90); cuff=np.zeros(len(X),bool); cuff[edge]=True; cuff&=isl; band=(hem|cuff); bust=np.exp(-((x-7.6)/4.5)**2-((y-114.5)/5.)**2)*(X[:,2]>0)*lo
    DM=Form(); lw=st(100,105,y)*st(122.5,117.5,y)*lo**2*st(-1.,2.5,X[:,2]); lw[edge]=0
    def lay(X,m=.62): r=np.hypot(X[:,0],X[:,2]); e=hat(np.maximum(DM(X)+m-r,0)*lw,F,6); return X+np.c_[X[:,0],0*r,X[:,2]]/np.maximum(r,1e-6)[:,None]*e[:,None]
    for it in range(6):
        N=normals(X,F); P=X.copy(); X,e=push(X,N,marg); X[band]=P[band]; X=P+(X-P)*(1-lw)[:,None]; X=lay(X); ell=np.full(len(X),(1.7,1.5,1.2,1.,.8,.6)[it])*(1+.6*bust); ell*=1-.8*st(89.5,87.8,y)*lo-.75*st(33.5,35.5,arm)*slv; X=fairn(X,F,ell,pin=edge); X=.5*(X+X[mir]*[-1,1,1])
    X=lay(X); X=fairn(X,F,1.5*bust+.05,pin=edge); X=.5*(X+X[mir]*[-1,1,1])
    N=normals(X,F); _,e=push(X,N,marg*.5); e[band]=0; e*=1-lw; X=X+N*hat(e,F)[:,None]; _,e=push(X,N,marg*.5); e[band]=0; e*=1-lw; print('left inside',(e>.05).sum(),e.max().round(2)); return dict(V=V,Q=Q,t=t,M=M,Q1=Q1,M2=M2,Q2=Q2,MM=MM,X=X,F=F,mir=mir,arm=arm,slv=slv,isl=isl,lw=lw,edge=edge,T1=T1,T2=T2)
RIDGE=[ # polyline in the front view, height, width, valley on one side (+ right / - left of the line, seen going down)
 ([(8.2,113.5),(9.6,106),(12.2,97),(14.6,90.8)],.62,1.25,.55),([(5.6,107),(7.4,99),(9.6,91)],.30,1.2,-.4),([(2.2,104),(3.4,98),(5.0,90.5)],.28,1.3,.3),
 ([(-8.6,112.5),(-10.4,105),(-12.8,97.5),(-15.2,91.2)],.55,1.35,-.55),([(-6.0,106),(-7.6,99.5),(-10.6,91.5)],.34,1.2,.4),([(-1.2,105),(-1.8,98),(-2.6,90.5)],.24,1.4,-.3),
 ([(12.9,125.2),(12.2,121),(12.6,116.5),(12.9,112)],.30,.85,.4),([(-13.0,125.6),(-12.4,121),(-12.8,116),(-13.2,111)],.30,.85,-.4),
 ([(9.5,125.8),(11.2,123.6),(12.8,121.5)],.18,.7,.3),([(-9.0,125.6),(-11.0,123.8),(-12.9,122.2)],.18,.7,-.3)]
RBACK=[([(5.5,117),(6.6,106),(8.8,96),(10.5,90.8)],.42,1.4,.4),([(-4.8,116),(-6.2,105),(-9.2,96),(-11.2,90.8)],.42,1.4,-.4),([(1.2,111),(.6,101),(1.8,91)],.26,1.5,.3),([(12.2,113),(12.6,104),(14.4,94)],.35,1.2,.4),([(-12.2,113),(-12.8,104),(-14.6,95)],.35,1.2,-.4)]
SLEEVE=[ # along the arm s, angle (0 top, 90 front, 180 under, 270 back); height, width in cm
 ([(3,70),(9,95),(16,120)],.34,.95,.4),([(4,300),(10,275),(17,245)],.34,.95,-.4),([(15,40),(21,75),(27,120)],.36,1.0,.45),([(19,20),(25,48),(31,95)],.34,.95,.4),([(16,330),(22,300),(28,250)],.36,1.0,-.45),([(26,350),(31,315),(34,270)],.30,.9,-.4),([(24,150),(29,175),(33,215)],.38,1.1,.4),([(27,60),(31,95),(34,140)],.30,.85,.4)]
class Neck:
    """depth of the cloth round the V, carried on over its edge without dents (thin plate through the cloth a little further away)"""
    def __init__(s,X,F,en):
        from scipy.interpolate import RBFInterpolator as RB
        N=normals(X,F); d=cKDTree(X[en]).query(X)[0]; k=np.where((d>1.5)&(d<6.5)&(X[:,1]>112)&(X[:,2]>1.5)&(N[:,2]>.35)&(abs(X[:,0])<10.5))[0]; k=k[np.argsort(X[k,1]+.37*X[k,0])][::max(1,len(k)//700)]; s.f=RB(X[k][:,:2],X[k,2],kernel='thin_plate_spline',smoothing=2.); s.front=Front(X,F); s.t=cKDTree(X[en][:,:2])
    def __call__(s,p): p=np.atleast_2d(p)[:,:2]; d=s.t.query(p)[0]; w=st(2.6,1.6,d)*(p[:,1]>113)*st(9.5,8.,abs(p[:,0])); z=s.front(p); k=w>0; z=z.copy(); z[k]+=(s.f(p[k])-z[k])*w[k]; return z
def neckline(X,F,edge,mir,XY):
    en=np.array([i for i in edge if XY[i,1]>112 and XY[i,2]>1.]); X=X.copy(); d=cKDTree(XY[en]).query(XY)[0]; N=normals(X,F); w=st(2.4,1.7,d)*(XY[:,2]>1.); X[:,:2]+=(XY[:,:2]-X[:,:2])*w[:,None]; nk=Neck(X,F,en); k=w>0; z=nk.f(X[k][:,:2]); X[k,2]+=(z-X[k,2])*(w*st(9.5,8.,abs(X[:,0])))[k]; X[:,2]-=.10*st(.6,.1,d)*(X[:,2]>1); return X
def folds(H):
    X,F=H['X'].copy(),H['F']; N=normals(X,F); isl,slv,arm=H['isl'],H['slv'],H['arm']; lo=1-slv; D=np.zeros(len(X)); y=X[:,1]
    prof=lambda d,sd,w,v: np.exp(-(d/w)**2)-abs(v)*np.exp(-((sd*np.sign(v)-1.75*w)/(w*.85))**2)
    ends=lambda t: st(0,.18,t)*st(1.,.80,t)*.0+np.sin(np.pi*np.clip(t,0,1))**.6
    for L,W in ((RIDGE,st(-.05,.35,N[:,2])),(RBACK,st(-.05,-.35,N[:,2]))):
        for ln,h,w,v in L: d,t,sd=seg(X[:,:2],ln,None); D+=h*prof(d,sd,w,v)*ends(t)*W*lo
    # gathers above the band
    a=np.arctan2(X[:,0]/16.5,(X[:,2]-.5)/12.); g=.5*np.sin(a*19+1.1*np.sin(a*3+.4))+.35*np.sin(a*31+.9*np.sin(a*5+1.3))+.3*np.sin(a*11+2.); D+=.30*g*st(88.2,89.6,y)*st(96.5,90.5,y)*lo
    for sg in (1,-1):
        k=isl&(np.sign(X[:,0]+1e-9)==sg); P=X[k]*[sg,1,1]-SH; s=P@U; n_=P@PN; z=P@PZ; c=np.interp(s,[0,12,30,36,42,46],[-1.2,-1.6,-1.4,-1.2,-.2,0.]); th=np.degrees(np.arctan2(z,n_-c))%360; R=4.9; sh=7*sg
        for ln,h,w,v in SLEEVE:
            ln=[(q[0]+.8*sg,q[1]) for q in ln]; c0=np.mean([q[1] for q in ln]); dt=(th-c0+180)%360-180; Pp=np.c_[s,np.radians(dt)*R]; l2=[(q[0],np.radians((q[1]-c0+180)%360-180)*R) for q in ln]; d,t,sd=seg(Pp,l2,None); D[k]+=h*prof(d,sd,w,v)*ends(t)*st(.5,3.,s)*st(36.,33.5,s)
        r=np.radians(th); D[k]+=(.34*np.sin(2*r+.7*sg)+.26*np.sin(3*r+1.9*sg)+.14*np.sin(5*r))*st(32.5,35.,s)*st(41.4,40.2,s); X[k]+=(U*[sg,1,1])[None]*((.55*np.sin(r+.6*sg)+.35*np.sin(2*r+2.*sg))*st(31.,35.,s)*st(41.2,39.8,s))[:,None]
    X=X+N*D[:,None]; XY=X.copy(); X=fairn(X,F,np.where(isl,.42,.5)*(1-.6*st(89.5,87.8,y)*lo),pin=np.array([i for i in H['edge'] if not(H['X'][i,1]>112 and H['X'][i,2]>1.)])); X=neckline(X,F,H['edge'],H['mir'],XY); N=normals(X,F); _,e=push(X,N,np.full(len(X),.30)); X=X+N*hat(e*(1-H['lw']),F)[:,None]; return X,D
# ------------------------------------------------------------ hood lying on the back: curves seam, outside x3, rim, lining x3 from the V to the middle of the back
# front part: seam (x,y), rim (x,y), height of the rim above the skin
FR=[((0,119.7),(0,120.5),None),((1.5,120.95),(1.05,121.5),None),((3.1,122.3),(2.5,123.25),None),((4.9,123.75),(4.0,125.1),1.55),((6.4,125.15),(5.4,126.55),1.35)]
SEC3=[
 [(8.0,126.3,None),(8.15,127.05,5.35),(7.85,127.65,5.2),(7.35,128.0,4.6),(6.9,127.95,3.75),(6.8,127.5,3.0),(7.2,127.1,2.5),(7.8,126.7,2.2)],
 [(9.9,127.0,None),(10.3,127.85,4.35),(9.85,128.75,4.25),(9.1,129.3,3.3),(8.4,129.3,2.15),(8.1,128.8,1.2),(8.2,128.3,.8),(8.5,127.9,.8)],
 [(11.9,127.55,None),(12.5,128.45,2.9),(12.0,129.85,2.95),(10.9,130.9,2.0),(9.85,130.85,.7),(9.3,130.2,-.2),(9.0,129.5,-.7),(8.9,129.0,-.8)],
 [(13.5,127.85,.3),(14.2,129.05,.95),(13.35,130.95,1.),(12.0,132.35,.3),(10.95,132.4,-.8),(10.1,131.6,-1.5),(9.4,130.5,-2.0),(9.0,129.7,-2.1)],
 [(13.75,127.6,-2.6),(14.4,128.95,-2.4),(13.55,131.3,-2.2),(12.35,133.0,-2.3),(11.3,133.45,-2.8),(10.3,132.7,-3.1),(9.4,131.1,-3.3),(8.7,130.0,-3.4)],
 [(13.1,126.3,-5.7),(13.9,127.9,-6.3),(13.35,131.2,-6.2),(12.0,133.35,-5.6),(10.75,133.95,-4.9),(9.6,133.1,-4.5),(8.7,131.3,-4.6),(8.1,130.0,-4.8)],
 [(11.2,123.4,-9.2),(12.5,123.3,-10.9),(12.7,128.4,-10.7),(11.1,132.75,-8.8),(9.3,133.95,-7.0),(8.2,133.0,-6.2),(7.4,131.2,-6.2),(6.9,129.8,-6.4)],
 [(8.0,119.5,-10.4),(9.2,117.1,-13.0),(9.4,124.2,-14.1),(8.1,131.4,-11.9),(6.5,133.5,-9.1),(5.8,132.5,-8.2),(5.3,130.8,-7.9),(5.0,129.4,-8.1)],
 [(4.4,115.8,-10.7),(5.0,113.1,-13.4),(5.1,121.2,-15.6),(4.3,130.2,-13.4),(3.5,132.9,-10.3),(3.1,132.0,-9.3),(2.8,130.3,-8.9),(2.7,128.8,-9.1)],
 [(0,114.3,-10.8),(0,111.6,-13.6),(0,120.2,-16.1),(0,129.8,-14.0),(0,132.5,-10.7),(0,131.6,-9.7),(0,129.9,-9.3),(0,128.5,-9.5)]]
def zat(V,Nn,p,k=10):
    m=(Nn[:,2]>.12); t=cKDTree(V[m][:,:2]); d,i=t.query(np.atleast_2d(p)[:,:2],k=k); w=1/(d+.15)**2; w/=w.sum(1,keepdims=True); a,n=V[m][i],Nn[m][i]; mm=(n*w[...,None]).sum(1); mm/=np.linalg.norm(mm,axis=1,keepdims=True); c=(a*w[...,None]).sum(1); q=np.atleast_2d(p); return c[:,2]-(mm[:,0]*(q[:,0]-c[:,0])+mm[:,1]*(q[:,1]-c[:,1]))/np.maximum(mm[:,2],.35),mm
def hood(T,nphi=40,nt=(15,6),sg=1,fr=None):
    """T: fitted torso (X,N). half as grid (stations, section points); sg: which side (folds differ a little)"""
    X,N=T; C=[]
    for S_,R_,h in FR:
        (zs,),n=zat(X,N,np.array([S_])); n=n[0]; s0=np.array([*S_,zs]); (zb,),nb_=zat(BX,BN,np.array([R_])); nb_=nb_[0]
        if h is None: (zr,),nr=zat(X,N,np.array([R_])); r0=np.array([*R_,zr])+nr[0]*.12
        else: r0=np.array([*R_,zb])+np.array([0,0,1.])*h/max(nb_[2],.5)*.8
        q=lambda t,e:s0+(r0-s0)*t+n*e; inn=lambda t,e:r0+(s0-r0)*t-n*e
        C.append([s0-n*.2,q(.25,.30),q(.55,.42),q(.86,.32),r0,inn(.10,.30),inn(.35,.42),inn(.7,.5)])
    for s in SEC3:
        s=[list(p) for p in s]
        if s[0][2] is None: s[0][2]=float(zat(X,N,np.array([s[0][:2]]))[0][0])-.15
        C.append([np.array(p,float) for p in s])
    C=np.array(C); C[0][:,0]=0; g=C[:,[0,2,4]]; d=np.linalg.norm(np.diff(g,axis=0),axis=2).mean(1); PH=np.r_[0,np.cumsum(d)]; PH/=PH[-1]
    f=np.linspace(0,1,241); D=PC(PH,C,axis=0)(f)
    from scipy.ndimage import gaussian_filter1d as gf
    E=np.concatenate([2*D[:1]-D[1:41][::-1],D,D[-41:-1][::-1]*[-1,1,1]]); E=gf(E,5.5,axis=0)[40:-40]; E[0]=D[0]; E[:,:,0][-1]=0
    t0=np.linspace(0,1,8); tt=np.r_[np.linspace(0,t0[4],nt[0]),np.linspace(t0[4],1,nt[1]+1)[1:]]; G=CS(t0,E,axis=1)(tt)
    # pleats at the sides that run together towards the front
    T1=tt/t0[4]; du=np.gradient(G,axis=0); dv=np.gradient(G,axis=1); n=np.cross(du,dv); n/=np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-9); mid=np.array([0,126,-5.]); 
    if ((G[120:200,3:8]-mid)*n[120:200,3:8]).sum()<0: n=-n
    a=lambda c,w:np.exp(-((f-c)/w)**2)[:,None]; gr=lambda c,w:np.exp(-((T1[None]-c[:,None])/w)**2); F=np.zeros(G.shape[:2])
    for c0,c1,h,w in (((.40,.64,.34,.075),(.70,.84,.26,.06)) if sg<0 else ((.33,.60,.32,.075),(.62,.80,.30,.065))): cc_=np.interp(f,[.25,.33,.50,.62,.75],[c1,c1,c0,c0*.97,c0*.9]); e=st(.27,.36,f)*st(.80,.60,f); F+=e[:,None]*(-h*gr(cc_,w)+.55*h*(gr(cc_-1.9*w,w*1.1)+gr(cc_+1.9*w,w*1.1))*.6)
    for c0,c1,h,w in ((.30,.22,.22,.10),(.55,.48,.26,.09),(.80,.76,.16,.07)): cc_=np.interp(f,[.7,.82,1.],[c0,c0,c1]); F+=(st(.70,.80,f)*st(1.,.93,f))[:,None]*(-h*gr(cc_,w)*(1. if sg<0 else .75))
    if fr is not None: # the seam lies on the cloth, the band just above it
        t=T1; xy=G[:,:,:2].reshape(-1,2)*[sg,1]; zc=fr(xy).reshape(G.shape[:2]); on=st(.34,.27,f)[:,None]*(t<=1.0)[None]; want=zc-.10+np.interp(t,[0,.10,.3,.6,.9,1.],[0,.36,.50,.55,.45,.30])[None]*(.45+.55*st(0,.12,f))[:,None]; low=np.maximum(want-G[...,2],0)*st(1.3,.5,t)[None]; G[...,2]+=on*np.where(t[None]<.02,want-G[...,2],low)
        far=(f>.27)&(f<.62); z0=fr(G[:,0,:2]*[sg,1]); d=np.where(far&(G[:,0,2]>-1.),z0-.12-G[:,0,2],0); d=np.clip(d,-1.5,1.5)*st(.62,.50,f); G[...,2]+=d[:,None]*np.clip(1-t/.45,0,1)[None]**1.5
    F*=(T1<.97)[None]; G=G+n*F[...,None]; G=gf(G,1.2,axis=0,mode='nearest'); G[0][:,0]=0; G[-1][:,0]=0
    i=np.rint(np.interp(np.linspace(0,1,nphi),np.linspace(0,1,241),np.arange(241))).astype(int); return G[i],f[i],tt
def hoodmesh(T,**k):
    A=hood(T,sg=1,**k); Bq=hood((T[0]*[-1,1,1],T[1]*[-1,1,1]),sg=-1,**k); G1,f,tt=A; G2=Bq[0]*[-1,1,1]; G2[0]=.5*(G1[0]+G2[0]); G1[0]=G2[0]; G2[-1]=.5*(G1[-1]+G2[-1]); G1[-1]=G2[-1]; G=np.concatenate([G2[::-1],G1[1:]]) # from the back over the viewer's left to the V and round the other side
    m,n=G.shape[:2]; I=np.arange(m*n).reshape(m,n); I[-1]=I[0]; Q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); V=G.reshape(-1,3); return V,Q,(m,n),np.r_[-f[::-1],f[1:]],tt
if __name__=='__main__':
    import rast; from rast import sheet; import cmpc; S='../out/r/'
    H=fit(); X,D=folds(H); H['Y']=X; F=H['F']; N=normals(X,F); pickle.dump(H,open('hood1.pkl','wb')); HV,HQ,(m,n),ph,tt=hoodmesh((X,N),fr=Front(X,F)); HF=tris(HV,HQ); HN=normals(HV,HF); j=np.tile(np.arange(n),m)
    # orientation: outside must look away from the middle of the body
    k=(j==5)&(HV[:,2]<-9); print('hood outwards',(HN[k]*(HV[k]-[0,124,-6])).sum(1).mean().round(3),'tris',len(HF))
    b=dict(V=BX,F=BF,N=BN,color=(.95,.8,.72)); o=dict(V=X,F=F,N=N,color=(.62,.62,.64)); h=dict(V=HV,F=HF,N=HN,color=np.where(j[:,None]>14,[.25,.26,.28],[.64,.64,.67]))
    sheet([rast.render([o,b,h],a,e,center=(0,108,0),span=60,size=(760,680),mode='clay',persp=.002) for a,e in ((0,0),(35,0),(90,0),(180,0),(145,10),(25,-25))],3,S+'h1.png')
    sheet([rast.render([o,b,h],a,e,center=(0,125,0),span=32,size=(900,800),mode='clay',persp=.002) for a,e in ((0,0),(40,15),(90,0),(180,0),(150,25),(-35,5))],3,S+'h3.png')
    cmpc.cmp([o,b,h],0,124,34,'h4.png',size=(900,900))
