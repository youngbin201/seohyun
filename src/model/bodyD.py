"""stage 2: subdivide once, clean surface (plain mannequin), bust, then arms down to the A-pose"""
from bodyC import *; from sculpt import *
def mirror_of(X): d,j=cKDTree(X).query(X*[-1,1,1]); return j
def stage2(B):
    import bodyC; P=B['P']; Y,wa,wl=bodyC.shape(B); Q=B['Q']; M,Q1=cc(len(P),Q); X=M@Y; n=len(X); L=umbrella(n,Q1); W=np.asarray(M@B['W']); m=mirror_of(X); print('mirror check',abs(X-X[m]*[-1,1,1]).max().round(6),(m[m]==np.arange(n)).all()); w_arm=M@wa
    ax,y,z=abs(X[:,0]),X[:,1],X[:,2]
    # even out the hip contour without shrinking it
    X=relax(X,L,st(72,80,y)*st(104,96,y)*st(5,10,ax),30,taubin=True)
    # plain front between belly and thighs: one smooth patch
    ax,y,z=abs(X[:,0]),X[:,1],X[:,2]; r=np.sqrt((ax/3.6)**2+((y-80.5)/4.6)**2); X=fill(X,L,(r<1)&(z>-3.5)&(y>76.4)); 
    ax,y,z=abs(X[:,0]),X[:,1],X[:,2]; X=relax(X,L,st(76,78,y)*st(92,84,y)*st(7,3,ax)*st(-5,-2,z),20)
    ab=st(94,97,X[:,1])*st(111,106,X[:,1])*st(-2,2,X[:,2]); X=relax(X,L,ab*.6,24)
    seat=st(77,80,y)*st(93,89,y)*st(-5,-7,z); X=relax(X,L,seat*.5,10,taubin=True)
    # neck pit: the throat runs into the chest without a shelf, the collar bones stay
    ax,y,z=abs(X[:,0]),X[:,1],X[:,2]; X[:,2]-=.95*np.exp(-((y-128.4)/1.8)**2)*st(7,1.5,ax)*st(2,4,z); X[:,2]+=.55*np.exp(-((y-131.2)/1.6)**2)*st(3.6,1.2,ax)*st(0,1.5,z); ax,y,z=abs(X[:,0]),X[:,1],X[:,2]; X=relax(X,L,st(129.4,131.,y)*st(135.5,134,y)*st(4.5,3,ax)*st(-1,1,z),40); ax,y,z=abs(X[:,0]),X[:,1],X[:,2]; X=relax(X,L,np.exp(-((y-129.4)/.8)**2)*st(2.6,1.2,ax)*st(1,2,z),8)
    # hip corner and seat corner
    ax,y,z=abs(X[:,0]),X[:,1],X[:,2]; X=relax(X,L,np.exp(-((y-91)/5)**2)*st(9,12.5,ax),70); y,z=X[:,1],X[:,2]; X=relax(X,L,np.exp(-((y-82.5)/3.6)**2)*st(-6.5,-8.5,z),40); y,z=X[:,1],X[:,2]; X[:,2]-=.35*np.exp(-((y-84)/4)**2)*st(-6,-9,z)
    return .5*(X+X[m]*[-1,1,1]),Q1,M,W,L,m,w_arm
TRI=[None]
def bust(X,L,m):
    s=np.where(X[:,0]>=0,1,-1.); P=X*np.c_[s,s*s,s*s]; x,y,z=P.T; r0=np.hypot(x-7.2,y-116.6); fr=st(1.,4.,z); P=fill(P,L,(r0<3.4)&(z>8)); x,y,z=P.T
    c=np.array([6.6,116.9,8.0]); r=np.sqrt(((x-c[0])/7.2)**2+((y-c[1]-.6)/8.0)**2); w=(1-st(.50,1.32,r))*fr; D=P-c; k=np.array([.17,.15,.42]); Q=P+D*k*w[:,None]
    low=np.exp(-((y-113.2)/3.4)**2)*np.exp(-((x-6.8)/5.0)**2)*fr*st(8,11,z); Q[:,1]-=.45*low; Q[:,2]+=.55*low
    Q[:,0]-=.60*np.exp(-((y-116.5)/6.)**2)*np.exp(-((x-3.0)/2.6)**2)*st(8.5,11,z)       # held together by the clothes
    g=.16; q=Q[:,0]; tight=(z>8.8)&(y>108)&(y<125); Q[:,0]=np.where(tight&(P[:,0]>.05),g+np.log1p(np.exp((q-g)/.18))*.18,q)
    # round, plain front: the height over the chest becomes one smooth dome
    for sg in (1,-1): x,y,z=Q.T; Q=dome(Q,TRI[0],(np.hypot(x-7.4,(y-115.8))<3.6)&(z>9.)&(s==sg))
    x,y,z=Q.T; Q=relax(Q,L,st(6.2,4.6,np.hypot(x-7.4,y-115.8))*st(9,11,z),6)
    x,y,z=Q.T; side=np.exp(-((x-12.8)/1.6)**2-((y-117)/6)**2)*st(-1,2,z)*st(11,8,z); Q=relax(Q,L,side,25)
    return Q*np.c_[s,s*s,s*s]
if __name__=='__main__':
    B=base(); X,Q1,M,W,L,m,wa=stage2(B); TRI[0]=tris(X,Q1); X=bust(X,L,m); X=.5*(X+X[m]*[-1,1,1]); pickle.dump(dict(X=X,Q=Q1,W=W,bn=B['bn'],m=m,wa=wa,M=M,J=B['J']),open('b2.pkl','wb'))
    from rast import sheet; f=tris(X,Q1); n=normals(X,f); k=[dict(V=X,F=f,N=n,color=(.96,.84,.77))]
    a=[render(k,a,0,center=(0,80,0),span=166,size=(560,1000)) for a in (0,45,90,180)]; sheet(a,4,S+'t9.png'); sheet([render(k,a,e,center=(0,104,0),span=66,size=(700,700)) for a,e in ((0,0),(40,0),(90,0),(20,-30),(0,25),(150,0))],3,S+'t9b.png')
