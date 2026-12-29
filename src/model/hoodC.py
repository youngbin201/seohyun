"""hoodie, final parts: shell (torso + sleeves) with folded-in hem and cuffs, hood, cords; pattern coordinates in cm"""
from hoodB import *
import hoodA
def loops(Q):
    """boundary loops of a quad mesh, in the direction of the faces"""
    e={}; 
    for k in range(4):
        for a,b in zip(Q[:,k],Q[:,(k+1)%4]): e[(a,b)]=1
    nx={a:b for (a,b) in e if (b,a) not in e}; L=[]
    while nx:
        a=next(iter(nx)); l=[a]; b=nx.pop(a)
        while b!=a and b in nx: l.append(b); b=nx.pop(b)
        L.append(np.array(l))
    return L
def lip(P,ax,prof):
    """rows that turn an edge inwards: prof = [(inwards, back into the garment)], ax = axis of the opening, pointing into the garment"""
    m=P.mean(0); r=P-m; r=r-(r@ax)[:,None]*ax; t=np.roll(P,-1,0)-np.roll(P,1,0); t/=np.linalg.norm(t,axis=1,keepdims=True); n=np.cross(t,ax); n/=np.linalg.norm(n,axis=1,keepdims=True); n*=np.sign((n*r).sum(1).mean()); return [P-n*a+ax*b for a,b in prof]
def cord(path,eyelet_n,w=.50,th=.15,n=16,tip=1.75):
    """flat cord with a thin metal tip, 6 points round"""
    from scipy.ndimage import gaussian_filter1d as gf
    p=np.array(path,float); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; L=l[-1]; s=np.r_[np.linspace(0,L-tip,n),np.array([L-tip+.02,L-tip+.08,L-.07,L])]; c=PC(l,p)(s); t=np.gradient(c,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); f=np.tile([0,0,1.],(len(s),1)); a=np.cross(t,f); a/=np.linalg.norm(a,axis=1,keepdims=True); f=np.cross(a,t); ww=np.interp(s,[0,.25,.7,L-tip-1.2,L-tip],[.30,.42,w,w,w*.86]); tt=np.full(len(s),th); ww[-4:]=[.20,.19,.19,.12]; tt[-4:]=[.20,.19,.19,.12]
    pr=[(-1,0),(-.72,.9),(.72,.9),(1,0),(.72,-.9),(-.72,-.9)]; X=np.stack([c+a*(ww*q[0])[:,None]+f*(tt*q[1])[:,None] for q in pr],1); m=len(s); I=np.arange(m*6).reshape(m,6); J=np.roll(I,-1,1); Q=np.stack([I[:-1],J[:-1],J[1:],I[1:]],-1).reshape(-1,4); cap=[[I[-1,3],I[-1,4],I[-1,5],I[-1,0]],[I[-1,1],I[-1,2],I[-1,3],I[-1,0]]]; return X.reshape(-1,3),np.r_[Q,cap],c,s,np.repeat(np.arange(m)>=n,6)
CORDS={-1:[(-5.35,125.2),(-5.45,121),(-5.32,117),(-5.05,114.5),(-4.80,112.9),(-4.75,111.0)],1:[(5.45,125.5),(5.55,121),(5.62,117.6),(5.62,116.1),(5.58,114.5)]}
def build():
    H=fit(); X,D=folds(H); H['Y']=X; F=H['F']; N=normals(X,F); en=np.array([i for i in H['edge'] if X[i,1]>112 and X[i,2]>1.]); fr=Neck(X,F,en); HV,HQ,(m,n),ph,tt=hoodmesh((X,N),fr=fr); HF=tris(HV,HQ)
    o=dict(H=H,X2=X,N2=N,corn=hoodA.CORN2,hood=dict(V=HV,Q=HQ,m=m,n=n,ph=ph,tt=tt)); n1=H['M'].shape[0]; o['n1']=n1
    L=[l for l in loops(H['Q1'])]; o['lips']=[]
    for l in L:
        y=X[l,1].mean(); x=X[l,0].mean()
        if y<86 and abs(x)<5: k='hem'; R=lip(X[l],np.array([0,1.,0]),[(.12,-.16),(.34,-.04),(.44,.9),(.50,2.6)])
        elif abs(x)>12: k='cuffL' if x>0 else 'cuffR'; R=lip(X[l],-U*np.array([1 if x>0 else -1,1,1]),[(.11,-.14),(.30,-.03),(.38,.7),(.42,2.0)])
        else: continue
        o['lips'].append((k,l,R)); print(k,len(l))
    # cords: hang from the band, lie on the chest, then hang free
    hf=Front(np.r_[X,HV],np.r_[F,HF+len(X)],box=(-19,19,100,134)); o['cords']={}
    for sg,p in CORDS.items():
        p=np.array(p); yy=np.linspace(p[0,1],p[-1,1],40); xx=PC(p[::-1,1],p[::-1,0])(yy); z=hf(np.c_[xx,yy])+.26; k=yy.argsort(); zz=z.copy(); ap=np.argmax(z); 
        for i in range(ap,len(z)): zz[i]=max(z[i],z[ap]-.10*(yy[ap]-yy[i])*.6)
        from scipy.ndimage import gaussian_filter1d as gf
        zz=gf(zz,2.,mode='nearest'); zz=np.maximum(zz,z); V,Q,c,s,tip=cord(np.c_[xx,yy,zz],None); o['cords'][sg]=dict(V=V,Q=Q,c=c,s=s,tip=tip)
    return o
def parts(o):
    """coloured meshes for previews (level 1 shell with level 2 normals)"""
    X,N,n1=o['X2'],o['N2'],o['n1']; H=o['H']; g=[]; base=np.array([.62,.61,.61]); g.append(dict(V=X,F=H['F'],N=N,color=base))
    h=o['hood']; HF=tris(h['V'],h['Q']); j=np.tile(np.arange(h['n']),h['m']); hn=normals(h['V'],HF); a=np.arange(h['n']); hn=hn.copy(); e=(hn[a]+hn[a+(h['m']-1)*h['n']]); e/=np.linalg.norm(e,axis=1,keepdims=True); hn[a]=e; hn[a+(h['m']-1)*h['n']]=e; g.append(dict(V=h['V'],F=HF,N=hn,color=np.where(j[:,None]>14.5,[.235,.245,.25],base)))
    for k,l,R in o['lips']:
        P=[X[l]]+R; m=len(l); V=np.concatenate(P); I=np.arange(len(V)).reshape(len(P),m); J=np.roll(I,-1,1); Q=np.stack([I[:-1],I[1:],J[1:],J[:-1]],-1).reshape(-1,4); f=tris(V,Q); nn=normals(V,f); mid=V.mean(0)
        if (nn[2*m:3*m]*(V[2*m:3*m]-mid)).sum()>0: Q=Q[:,::-1]; f=tris(V,Q); nn=normals(V,f)
        g.append(dict(V=V,F=f,N=nn,color=base*.8))
    for sg,c in o['cords'].items(): f=tris(c['V'],c['Q']); g.append(dict(V=c['V'],F=f,N=normals(c['V'],f),color=np.where(c['tip'][:,None],[.5,.5,.52],[.72,.71,.71])))
    return g
if __name__=='__main__':
    import rast; from rast import sheet; import cmpc; S='../out/r/'
    o=build(); pickle.dump(o,open('hoodie2.pkl','wb')); g=parts(o); b=dict(V=BX,F=BF,N=BN,color=(.95,.8,.72)); print('tris: shell',2*len(o['H']['Q1']),'hood',2*len(o['hood']['Q']),'lips',sum(2*4*len(l) for _,l,_ in o['lips']),'cords',sum(2*len(c['Q']) for c in o['cords'].values()))
    sheet([rast.render(g+[b],a,e,center=(0,108,0),span=60,size=(760,680),mode='clay',persp=.002) for a,e in ((0,0),(35,0),(90,0),(180,0),(145,10),(25,-25))],3,S+'h1.png')
    sheet([rast.render(g+[b],a,e,center=c,span=s,size=(900,800),mode='clay',persp=.002) for a,e,c,s in ((0,0,(0,121,0),16),(40,15,(0,120,5),24),(75,0,(0,118,5),30),(20,-35,(3,84,5),30),(0,0,(28,88,0),20),(-35,5,(-28,88,0),20))],3,S+'h3.png')
    cmpc.cmp(g+[b],0,117,38,'h4.png',size=(900,900))
