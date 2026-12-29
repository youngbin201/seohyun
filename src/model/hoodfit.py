"""last fit of the hoodie to the drawing: every ring of a sleeve gets the width, place and fold corners it has in the drawing (measured in the drawing's pose, carried back to the rest pose), cords laid out again"""
import sys
from draw_clean import *; from hoodmesh import *; from posing import skin_sleeve; from hoodC import cord,Front; from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter1d
from draw_clean import K,GY,CX
CORDS={-1:([(-5.35,125.3),(-5.36,121.5),(-5.30,117.5),(-5.06,114.6),(-4.86,112.85),(-4.62,110.95)],.55),1:([(5.72,125.7),(5.56,122.8),(5.60,119.5),(5.70,116.15),(5.62,114.5)],.48)}
def smooth_n(V,F,N0,V0):
    """normals of the moved mesh; keeps what the finer level added to the old ones"""
    key=np.round(V0*200).astype(np.int64); _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel()
    def f(P): n=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); o=np.zeros((inv.max()+1,3)); [np.add.at(o,inv[F[:,k]],n) for k in range(3)]; o=o[inv]; return o/np.maximum(np.linalg.norm(o,axis=1,keepdims=True),1e-9)
    a=f(V)+(N0-f(V0)); return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-9)
def cuffs(m):
    """the end of each sleeve goes with the hand (helpers.CUFF) and is wide enough, front to back, for palm and thumb"""
    from retarget import J0; W=m['W']; row=m['row']; l=np.where(m['part']==6)[0]
    for p,S in ((2,'L'),(3,'R')):
        s=np.where(m['part']==p)[0]; r=row[s,0]; h=BONES.index('hand'+S); w=J0['hand'+S]; f=w-J0['lowerArm'+S]; f/=np.linalg.norm(f); sd=np.array([0,0,1.])-f*f[2]; sd/=np.linalg.norm(sd)
        k=st(16.6,18.8,r); W[s]*=(1-k)[:,None]; W[s,h]+=k; V=m['V']; u=np.unique(np.round(r,2)); mid=np.array([V[s[abs(r-q)<.01]].mean(0)@sd for q in u]); e=(V[s]@sd)-np.interp(r,u,mid); add=e*.50*st(14.,18.6,r)+.45*st(15.5,19.,r); dl=np.zeros(len(l)); dd,j=cKDTree(V[s[r>13]]).query(V[l]); near=dd<1.6; dl[near]=add[r>13][j[near]]; W[l[near]]=W[s[r>13][j[near]]]; V[s]+=add[:,None]*sd; V[l]+=dl[:,None]*sd
def fit(m,rep=True):
    cuffs(m)
    R,P=drawing_pose(); V0=m['V'].copy(); pose=lambda V:skin_sleeve(V,m['W'],R,P,0); Vd=pose(V0); A=np.stack([pose(V0+np.eye(3)[k])-Vd for k in range(3)],2)   # rest -> pose, per vertex
    RS={k:v for k,v in R.items()}; PS=dict(P); helpers.sleeves(RS,PS); D=np.zeros_like(V0); row=m['row']
    for p,O,I in ((3,OUTL,INL),(2,OUTR,INR)):
        O,I=np.array(O),np.array(I); s=np.where(m['part']==p)[0]; r=row[s,0]; c=np.cos(row[s,1]*np.pi/8); u=np.unique(np.round(r,2)); off=[]
        for q in u:
            g=abs(r-q)<.01; a=Vd[s[g&(c>.999)]].mean(0)[:2]; b=Vd[s[g&(c<-.999)]].mean(0)[:2]; w=[np.array([np.interp(q,np.arange(21),T[:,k]) for k in (0,1)]) for T in (O,I)]; off.append(np.r_[(w[0]-a)*np.interp(q,[1,5],[0,1]),(w[1]-b)*np.interp(q,[4,8],[0,1])])
        off=np.array(off); d=np.stack([np.interp(r,u,off[:,k]) for k in range(4)],1); t=(1+c)/2; D[s,:2]=d[:,2:]*(1-t)[:,None]+d[:,:2]*t[:,None]
        # depth: a ring that moved along the arm stays round the arm
        S_='L' if p==2 else 'R'; ax_=J0['hand'+S_]-J0['lowerArm'+S_]; ax_/=np.linalg.norm(ax_); a1,a2=RS['sleeveLower'+S_][0]@ax_,RS['sleeveCuff'+S_][0]@ax_; K_=np.array([PS['upperArm'+S_][0],PS['lowerArm'+S_][0],PS['hand'+S_][0],PS['hand'+S_][0]+a2*12]); line=np.concatenate([a+(b-a)*np.linspace(0,1,200)[:,None] for a,b in zip(K_[:-1],K_[1:])]); G=[s[abs(r-q)<.01] for q in u]; dz=[]
        for g in G: c0=Vd[g].mean(0); o0=c0-line[np.linalg.norm(line-c0,axis=1).argmin()]; c1=c0[:2]+D[g,:2].mean(0); k=np.linalg.norm(line[:,:2]+o0[:2]-c1,axis=1).argmin(); dz.append((line[k]+o0-c0)[2])
        dz=gaussian_filter1d(np.array(dz),1.); dz*=st(2.,6.,u); D[s,2]+=np.interp(r,u,dz); print('depth of the rings',S_,dz[::3].round(1))
        # in the drawing folds and cuff run straight across the arm: their rings are seen edge-on
        for q,g in zip(u,G):
            if q<7: continue
            w=[np.array([np.interp(q,np.arange(21),T[:,k]) for k in (0,1)]) for T in (O,I)]; e=(w[0]-w[1])/np.linalg.norm(w[0]-w[1]); n2=np.array([-e[1],e[0]]); n2=n2 if n2[1]<0 else -n2; dev=(Vd[g,:2]+D[g,:2]-w[1])@n2; a3=a1+(a2-a1)*st(16.6,18.8,q); a3/=np.linalg.norm(a3); D[g]-=(.88*st(7.,10.,q)*dev/(a3[:2]@n2))[:,None]*a3
        # the folded-in edge of the cuff goes with the cloth right outside it
        l=np.where(m['part']==6)[0]; e=s[r>13]; dd,j=cKDTree(V0[e]).query(V0[l]); near=l[dd<1.6]; D[near]=D[e[j[dd<1.6]]]
    h=np.where((m['part']==4)|(m['part']==5))[0]; D[h,0]-=.65*st(-7.5,-12.,V0[h,0])*st(127.,128.6,V0[h,1])   # the hood stands a little wider on her right
    V=V0+np.einsum('nij,nj->ni',np.linalg.inv(A),D); q=m['part']<7; N=m['N'].copy(); f=m['F'][q[m['F']].all(1)]; N[q]=smooth_n(V,f,m['N'],V0)[q]; mv=np.linalg.norm(V-V0,axis=1)
    if rep: print('moved: mean',mv[mv>0].mean().round(2),'max',mv.max().round(2),'cm')
    m['V']=V; m['N']=np.where((mv>1e-6)[:,None],N,m['N'])
    # cords
    k=m['part']<5; ff=m['F'][k[m['F']].all(1)]; hf=Front(V,ff,box=(-19,19,100,134))
    from scipy.interpolate import PchipInterpolator as PC; from scipy.ndimage import gaussian_filter1d as gf
    import cords
    for sg in (-1,1):
        n_=cords.NR; m['cords'][sg]=cords.lay(sg,hf); X=m['cords'][sg]['V']; zz=m['cords'][sg]['c'][:,2]
        v=np.where(m['part']==(7 if sg>0 else 8))[0]; g=np.arange(n_*6).reshape(n_,6); g=np.c_[g,g[:,0]].ravel(); m['V'][v]=X[g]; fc=m['F'][(m['F']>=v[0]).all(1)&(m['F']<=v[-1]).all(1)]-v[0]; nn=normals(X[g],fc); a_=np.arange(n_)*7; e=nn[a_]+nn[a_+6]; e/=np.maximum(np.linalg.norm(e,axis=1,keepdims=True),1e-9); nn[a_]=e; nn[a_+6]=e; ctr=X[g].reshape(n_,7,3)[:,:6].mean(1)
        if (nn*(X[g]-np.repeat(ctr,7,0))).sum()<0: nn=-nn
        m['N'][v]=nn; print('cord',sg,'z top/end',zz[0].round(1),zz[-1].round(1))
    return m
if __name__=='__main__':
    import chestfit; m=build(); V1=chestfit.apply(m); q_=m['part']<7; f_=m['F'][q_[m['F']].all(1)]; m['N'][q_]=smooth_n(V1,f_,m['N'],m['V'])[q_]; m['V']=V1; m=fit(m); pickle.dump(m,open('hoodmesh.pkl','wb')); s=m['src']>=0; pickle.dump((m['src'][s],m['V'][s]),open('hoodfit_x.pkl','wb')); fn=np.cross(m['V'][m['F'][:,1]]-m['V'][m['F'][:,0]],m['V'][m['F'][:,2]]-m['V'][m['F'][:,0]]); fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12); d=(fn*m['N'][m['F']].mean(1)).sum(1); print('normals against faces',[(p,round(float((d[m['part'][m['F'][:,0]]==p]<0).mean()),3)) for p in range(9)],'nan',np.isnan(m['V']).any(),np.isnan(m['N']).any())
