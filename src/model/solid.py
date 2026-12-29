"""Volumes of the dressed torso and pelvis (sleeves left out) used to keep arms and hands outside of the character while retargeting."""
import pickle,os,numpy as np
from scipy.ndimage import distance_transform_edt as edt, label, map_coordinates
LO=np.array([-27.,66.,-22.]); HI=np.array([27.,147.,24.]); H=.75; C='../data/solid.pkl'
def build():
    from fields import body_field
    from body import BONES
    M=pickle.load(open('../data/meshes.pkl','rb')); ax=[np.arange(LO[k],HI[k]+1e-6,H) for k in range(3)]; G=np.stack(np.meshgrid(*ax,indexing='ij'),-1); body=(body_field()(G.reshape(-1,3)).reshape(G.shape[:3])<0); arm=[BONES.index(b+S) for S in 'LR' for b in ('upperArm','upperArmTwist','lowerArm','lowerArmTwist','hand')]
    # the trunk alone: whatever lies next to skin that moves with the arms is left out (the stump of the rest-pose arm used to hold hanging arms away from the body)
    from scipy.spatial import cKDTree
    body&=(abs(G[...,0])<20)&(G[...,1]<141.5); B=M['body']; wa=B['W'][:,arm].sum(1); I=np.argwhere(body); d,j=cKDTree(B['V']).query(LO+I*H,k=6); w=1/np.maximum(d,.05)**2; a=(wa[j]*w).sum(1)/w.sum(1); body[tuple(I[a>.38].T)]=False
    out={}
    for wear in ('bare','dressed'):
        s=body.copy()
        if wear=='dressed':
            for k in ('hoodie','shorts'):
                m=M[k]; V=m['V']; T=m['T']; sel=(m['W'][:,arm].sum(1)<.55); 
                if k=='hoodie': sel&=(m['isl']<2)
                T=T[sel[T].all(1)]; a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; P=np.vstack([(a+b+c)/3,a,b,(a+b)/2,(b+c)/2,(a+c)/2]); I=np.round((P-LO)/H).astype(int); ok=((I>=0)&(I<s.shape)).all(1); s[tuple(I[ok].T)]=True
            r=3.0; c=edt(~s)*H<r; c=edt(c)*H>r; s|=c; lab,_=label(~s); s=~(lab==lab[0,-1,0])
        y=G[...,1]
        for part,sel in (('upperChest',y>99),('hips',y<107)):
            q=s&sel; d=(edt(~q)-edt(q)+np.where(q,.5,-.5))*H; out[wear,part]=(d.astype(np.float32),[a.astype(np.float32) for a in np.gradient(d,H)])
    pickle.dump(out,open(C,'wb')); return out
class Solid:
    def __init__(s,J0,wear='dressed'):
        g=pickle.load(open(C,'rb')) if os.path.exists(C) else build(); s.g={p:g[wear,p] for w,p in g if w==wear}; s.J=J0
    def __call__(s,X,R,P):
        """X (n,k,3) world -> signed distance and outward direction"""
        n,k=X.shape[:2]; D=np.full((n,k),1e3); N=np.zeros((n,k,3))
        for b,(d,g) in s.g.items():
            q=np.einsum('nji,nkj->nki',R[b],X-P[b][:,None])+s.J[b]; c=((q-LO)/H).reshape(-1,3).T; cc=np.clip(c,0,np.array(d.shape)[:,None]-1); v=map_coordinates(d,cc,order=1).reshape(n,k)+np.linalg.norm((c-cc)*H,axis=0).reshape(n,k); u=np.stack([map_coordinates(a,cc,order=1) for a in g],-1).reshape(n,k,3); u=np.einsum('nij,nkj->nki',R[b],u); m=v<D; D=np.where(m,v,D); N=np.where(m[...,None],u,N)
        return D,N/np.maximum(np.linalg.norm(N,axis=-1,keepdims=True),1e-6)
if __name__=='__main__': o=build(); print({k:(v[0].shape,round(float((v[0]<0).sum()*H**3/1000),1)) for k,v in o.items()})
