"""stage 3: arms down to a 40 degree A-pose (as-rigid-as-possible bend, so that shoulder and armpit keep their volume)"""
from bodyD import *
J0=np.array([13.2,126.2,-1.2]); DOWN=np.radians(50); CLAV=np.radians(7); SC=np.array([1.8,128.4,2.2])
def joints_T(B):
    """joint positions of the re-proportioned T-pose"""
    j=B['J']; f=PC(*np.array(FY).T); g=lambda n:j[n]; o={}
    arm=lambda p:np.array([J0[0]+(p[0]-SH0[0])*AL,J0[1]+(p[1]-SH0[1])*1.1,J0[2]+(p[2]-SH0[2])*1.06])
    o['upperArmL']=J0.copy(); o['lowerArmL']=arm(g('J_Bip_L_LowerArm')); o['handL']=arm(g('J_Bip_L_Hand'))
    for a,b in (('Thumb','thumb'),('Index','index'),('Middle','middle'),('Ring','ring'),('Little','pinky')):
        for k in '123': o[f'{b}{k}L']=arm(g(f'J_Bip_L_{a}{k}'))
        o[f'{b}4L']=arm(g(f'J_Bip_L_{a}3_end')) if f'J_Bip_L_{a}3_end' in j else None
    return o
def down(p,w=1.):
    """clavicle lowers a little, then the arm turns about the shoulder"""
    c=SC+(p-SC)@rotz(-CLAV*w).T; s=SC+(J0-SC)@rotz(-CLAV*w).T; return s+(c-s)@rotz(-(DOWN-CLAV)*w).T
def apose(X,F,L,m,wa):
    s=np.where(X[:,0]>=0,1,-1.); ax=abs(X[:,0]); n=len(X); P=X*np.c_[s,s*s,s*s]
    far=(ax>21.5)&(wa>.5); T=P.copy(); T[far]=down(P[far])
    core=(ax<7.5)|((P[:,1]<112))|((P[:,1]>131.5)&(ax<9)); core&=~far; fx=np.where(far|core)[0]
    # first guess: smooth blend of the turn along the arm, spread over ten steps so nothing flips
    t=st(8.,20,ax)*st(108,121,P[:,1]); C=P.copy(); 
    for k in range(6): C=np.where((far|core)[:,None],np.where(far[:,None],down(P,(k+1)/6),P),P*0+C); 
    G=np.stack([down(P,q)[i] for i,q in enumerate(t)]) if False else P.copy(); u=np.unique(np.round(t,2)); 
    for q in u: k=np.round(t,2)==q; G[k]=down(P[k],q)
    G[fx]=T[fx]; Y,_=bend(P,F,fx,T[fx],it=60,alpha=.25,init=G); Y=relax(Y,L,np.exp(-((Y[:,0]-14.5)/3.2)**2-((Y[:,1]-118.5)/4.)**2),16); Y=Y*np.c_[s,s*s,s*s]; return .5*(Y+Y[m]*[-1,1,1])
if __name__=='__main__':
    from rast import sheet; B=base(); X,Q1,M,W,L,m,wa=stage2(B); import bodyD; bodyD.TRI[0]=tris(X,Q1); X=bust(X,L,m); X=.5*(X+X[m]*[-1,1,1]); F=tris(X,Q1); Y=apose(X,F,L,m,wa); pickle.dump(dict(T=X,X=Y,Q=Q1,W=W,bn=B['bn'],m=m,wa=wa,M=M,J=B['J'],JT=joints_T(B)),open('b3.pkl','wb'))
    f=tris(Y,Q1); n=normals(Y,f); k=[dict(V=Y,F=f,N=n,color=(.96,.84,.77))]
    sheet([render(k,a,0,center=(0,80,0),span=166,size=(660,1000)) for a in (0,45,90,180)],4,S+'t10.png'); sheet([render(k,a,e,center=(0,120,0),span=50,size=(700,700)) for a,e in ((0,0),(40,0),(90,0),(20,-30),(0,30),(150,0))],3,S+'t10b.png')
