"""hoodie: quad cage in the A-pose from the concept's silhouette (centimetres, right half x>0 built, then mirrored)"""
import os,pickle,numpy as np,scipy.sparse as sp
from scipy.interpolate import PchipInterpolator as PC, CubicSpline as CS
from scipy.spatial import cKDTree
from mesh2 import *; from sculpt import *
B=pickle.load(open(os.environ.get('BODY','b3.pkl'),'rb')); BX,BQ=B['X'],B['Q']; BF=tris(BX,BQ); BN=normals(BX,BF)
from bodyE import down,J0
JT=B['JT']; SH=down(J0[None])[0]; EL=down(JT['lowerArmL'][None])[0]; WR=down(JT['handL'][None])[0]
U=(WR-SH)/np.linalg.norm(WR-SH); PZ=np.array([0,0,1.])-U*U[2]; PZ/=np.linalg.norm(PZ); PN=np.cross(PZ,U); PN*=np.sign(PN[1]) # along the arm, front, up
LEN=np.linalg.norm(WR-SH)
f1=lambda t:PC(*np.array(sorted(t)).T)
# ------------------------------------------------------------ torso rings
A_=f1([(82.7,16.75),(84.2,16.75),(86.6,16.5),(87.3,16.35),(88.6,17.0),(90.6,17.5),(93.5,16.7),(97,15.7),(101,15.0),(105,14.6),(108.5,14.45),(111.5,14.5),(114,14.5)])
ZF=f1([(82.7,11.2),(84.2,11.3),(86.6,11.5),(87.3,11.4),(88.6,12.5),(90.6,13.3),(93.5,13.3),(97,13.0),(101,12.9),(105,13.5),(108.5,14.6),(111.5,15.6),(114,16.0)])
ZB=f1([(82.7,-10.9),(84.2,-11.1),(86.6,-11.2),(87.3,-11.1),(88.6,-11.8),(90.6,-12.1),(93.5,-11.6),(97,-10.8),(101,-10.2),(105,-9.9),(108.5,-9.8),(111.5,-9.9),(114,-10.1)])
ZM=f1([(82.7,.2),(90,.4),(100,.8),(111.5,.8)])
PWF=f1([(82,2.5),(90,2.7),(100,2.6),(111.5,2.9)]); PWB=f1([(82,2.4),(100,2.5),(111.5,2.6)])
NF,NR=10,8
def quarter(a,z0,zm,p,n):
    """n+1 points from the middle (0,z0) to the side (a,zm), even arc length"""
    t=np.linspace(0,np.pi/2,400); x=a*np.sin(t)**(2/p); z=zm+(z0-zm)*np.cos(t)**(2/p); l=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(z)))]; q=np.linspace(0,l[-1],n+1); return np.stack([np.interp(q,l,x),np.interp(q,l,z)],1)
def ring(y):
    f=quarter(A_(y),ZF(y),ZM(y),PWF(y),NF); b=quarter(A_(y),ZB(y),ZM(y),PWB(y),NF); return np.c_[f[:,0],np.full(NF+1,y),f[:,1]],np.c_[b[:,0],np.full(NF+1,y),b[:,1]]
def along(P,n,w=None):
    P=np.array(P,float); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; t=np.linspace(0,l[-1],n+1) if w is None else np.asarray(w)*l[-1]; return CS(l,P)(t) if len(P)>2 else np.stack([np.interp(t,l,P[:,k]) for k in range(3)],1)
def coons(bot,top,left,right):
    """bot/top (n+1,3), left/right (m+1,3) -> grid (m+1,n+1,3)"""
    n,m=len(bot)-1,len(left)-1; u=np.linspace(0,1,n+1)[None,:,None]; v=np.linspace(0,1,m+1)[:,None,None]; return (1-v)*bot[None]+v*top[None]+(1-u)*left[:,None]+u*right[:,None]-((1-u)*(1-v)*bot[0]+u*(1-v)*bot[-1]+(1-u)*v*top[0]+u*v*top[-1])
YU=111.5
RY=[82.7,84.4,86.4,87.1,87.9,89.2,90.9,93.2,96.0,99.0,102.2,105.4,108.5,YU]
NECKF=[(0,119.55,12.8),(1.25,121.25,11.8),(2.75,123.2,9.9),(4.4,125.12,7.4),(6.05,126.65,5.1),(7.9,127.95,2.9),(9.8,129.4,-1.6)]
NECKB=[(0,126.4,-9.2),(2.2,126.6,-9.1),(4.4,127.0,-8.6),(6.5,127.6,-7.6),(8.2,128.3,-6.1),(9.4,129.1,-4.0),(9.8,129.4,-1.6)]
SHO=[(9.8,129.4,-1.6),(11.6,129.6,-1.7),(13.6,129.4,-1.8),(15.7,128.5,-1.8)]
ARMF=[(14.5,YU,.8),(14.45,113.6,3.6),(14.25,116.0,5.4),(14.15,118.6,6.0),(14.2,121.2,5.6),(14.5,123.6,4.2),(15.1,126.4,1.7),(15.7,128.5,-1.8)]
ARMB=[(14.5,YU,.8),(14.45,113.6,-2.6),(14.25,116.0,-5.0),(14.15,118.6,-6.6),(14.2,121.2,-7.2),(14.5,123.6,-6.6),(15.1,126.4,-5.0),(15.7,128.5,-1.8)]
# sleeve: position along the arm at the top / at the bottom, upper and lower edge measured from the arm axis, depth factor
SL=[(4.6,14.6,4.75,-8.0,.93),(8.6,17.0,4.6,-7.9,.93),(12.6,19.6,4.5,-7.8,.94),(16.4,22.2,4.4,-7.7,.95),(20.2,24.6,4.35,-7.7,.96),(23.8,27.0,4.5,-7.7,.96),(27.2,29.3,4.75,-7.6,.97),(30.3,31.4,4.8,-7.5,.98),(33.0,33.5,4.75,-7.3,1.0),(35.0,35.1,4.6,-6.9,1.02),(36.1,36.1,4.1,-6.2,1.0),(36.3,36.4,3.55,-5.4,.95),(37.0,37.1,3.75,-5.6,.98),(38.3,38.3,4.6,-6.2,1.04),(39.9,39.9,4.75,-5.9,1.05),(41.0,41.0,4.2,-4.9,1.02),(41.2,41.2,3.55,-4.1,.98),(41.9,41.9,3.3,-3.6,.98),(43.4,43.4,3.35,-3.45,.99),(45.2,45.2,3.35,-3.3,.99)]
def sleeve_ring(q,n):
    st_,sb,no,ni,k=q; th=np.arange(n)*2*np.pi/n; c,s=np.cos(th),np.sin(th); sa=st_+(sb-st_)*(1-c)/2; m=(no+ni)/2; h=(no-ni)/2; return SH+U*sa[:,None]+PN*(m+h*c)[:,None]+PZ*(h*k*s)[:,None]
def cage():
    V=[];idx={}
    def vid(p): 
        key=tuple(np.round(p,4)); 
        if key not in idx: idx[key]=len(V); V.append(np.array(p,float))
        return idx[key]
    Q=[]; tag=[]; corn=[]
    def quad(G,flip,t):
        m,n=len(G)-1,len(G[0])-1; I=[[vid(p) for p in r] for r in G]
        for j in range(m):
            for i in range(n): q=[I[j][i],I[j][i+1],I[j+1][i+1],I[j+1][i]]; c=[(j,i),(j,i+1),(j+1,i+1),(j+1,i)]; Q.append(q[::-1] if flip else q); corn.append(c[::-1] if flip else c); tag.append((t,j,i))
        return I
    R=[ring(y) for y in RY]; quad([r[0] for r in R],False,0); quad([r[1] for r in R],True,1)
    nf=6; tf=np.r_[along(NECKF,nf),along(SHO,NF-nf)[1:]]; tb=np.r_[along(NECKB,nf),along(SHO,NF-nf)[1:]]
    af,ab=along(ARMF,NR),along(ARMB,NR); af[0]=ab[0]=R[-1][0][-1]; af[-1]=ab[-1]=tf[-1]
    lf=along([R[-1][0][0],(0,115.2,16.0),(0,117.3,15.0),NECKF[0]],NR); lb=along([R[-1][1][0],(0,117,-10.5),(0,122.5,-10.3),NECKB[0]],NR); lf[0]=R[-1][0][0]; lb[0]=R[-1][1][0]
    gf=coons(R[-1][0],tf,lf,af); gb=coons(R[-1][1],tb,lb,ab); quad(gf,False,2); quad(gb,True,3)
    # sleeve, ring 0 is the armhole: top -> front -> underarm -> back
    r0=[*af[::-1],*ab[1:-1]]; n=len(r0); rings=[np.array(r0)]+[sleeve_ring(q,n) for q in SL]
    if True: # ease the first rings so that the armhole curve fades out
        pass
    G=[np.r_[r,r[:1]] for r in rings]; quad(G,False,4)
    global CORN; CORN=np.array(corn,float); return np.array(V),np.array(Q),np.array(tag)
def mirror(V,Q,tag):
    n=len(V); mid=abs(V[:,0])<1e-6; mp=np.arange(n)+n; mp[mid]=np.where(mid)[0]; W=np.r_[V,V*[-1,1,1]]; u=np.unique(np.r_[Q.ravel(),mp[Q].ravel()]); r=np.full(2*n,-1); r[u]=np.arange(len(u)); Q2=np.r_[Q,mp[Q][:,::-1]]; t=np.r_[np.c_[tag,np.zeros(len(tag),int)],np.c_[tag,np.ones(len(tag),int)]]; globals().__setitem__('CORN2',np.r_[CORN,CORN[:,::-1]]); return W[u],r[Q2],t
if __name__=='__main__':
    import rast; from rast import sheet; S='../out/r/'
    ax=np.linalg.norm(U); print('arm length',LEN.round(2),'dir',U.round(3),'elbow at',((EL-SH)@U).round(2),((EL-SH)@PN).round(2),((EL-SH)@PZ).round(2))
    wa=B['wa']>.5; q=BX[wa&(BX[:,0]>0)]-SH; s,n_,z=q@U,q@PN,q@PZ
    for a in range(2,48,3): k=abs(s-a)<.8; print(a,'up',n_[k].max().round(2),'down',n_[k].min().round(2),'front',z[k].max().round(2),'back',z[k].min().round(2)) if k.any() else None
    V,Q,t=cage(); V,Q,t=mirror(V,Q,t); print(len(V),len(Q)); M,Q1=cc(len(V),Q); M2,Q2=cc(M.shape[0],Q1); X=M2@(M@V); F=tris(X,Q2); N=normals(X,F); print(len(X),len(F))
    b=dict(V=BX,F=BF,N=BN,color=(.95,.8,.72)); o=dict(V=X,F=F,N=N,color=(.62,.62,.64)); w=dict(V=V,F=Q,N=None,color=(.6,.62,.68))
    sheet([rast.render([o,b],a,e,center=(0,105,0),span=62,size=(760,620),mode='clay',persp=.002) for a,e in ((0,0),(35,0),(90,0),(180,0),(145,10),(25,-25))],3,S+'h1.png')
    sheet([rast.render([w],a,e,center=(12,108,0),span=56,size=(900,760),mode='clay',wire=1) for a,e in ((0,0),(180,0),(60,15),(90,0))],2,S+'h2.png')
