"""welding, quad recovery and Catmull-Clark subdivision as sparse matrices (so that morphs, weights and masks follow the shape)"""
import numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
def weld(V,F,tol=1e-3,extra=None):
    """vertices at one place become one; returns new index per old vertex (-1 unused), representative old index"""
    from scipy.spatial import cKDTree
    u=np.unique(F); X=V[u]; pr=cKDTree(X).query_pairs(tol,output_type='ndarray'); n,l=connected_components(sp.coo_matrix((np.ones(len(pr)),(pr[:,0],pr[:,1])),shape=(len(X),len(X))),directed=False)
    mp=np.full(len(V),-1); mp[u]=l; rep=np.zeros(n,int); rep[l[::-1]]=u[::-1]; return mp,rep
def quads(V,F):
    """turn a triangle mesh that was cut from quads back into quads: best rectangles first. Returns polys (n,4) with -1 for triangles, and per corner the old (face,corner)"""
    n=len(F); e={}
    for k in range(3):
        for f,(a,b) in enumerate(zip(F[:,k],F[:,(k+1)%3])): e.setdefault((min(a,b),max(a,b)),[]).append((f,k))
    N=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12); C=[]
    for (a,b),L in e.items():
        if len(L)!=2: continue
        (f,i),(g,j)=L; q=[F[f][(i+2)%3],F[f][i],F[g][(j+2)%3],F[f][(i+1)%3]]; P=V[q]; E=np.roll(P,-1,0)-P; l=np.maximum(np.linalg.norm(E,axis=1),1e-9); u=E/l[:,None]; c=np.abs((u*np.roll(u,-1,0)).sum(1)); 
        cost=c.max()*1.0+c.mean()+2*(1-N[f]@N[g])-(.9 if abs(f-g)==1 else 0); C.append((cost,f,i,g,j))
    C.sort(); used=np.zeros(n,bool); Q=[]; K=[]
    for cost,f,i,g,j in C:
        if used[f] or used[g] or cost>1.7: continue
        used[f]=used[g]=True; Q.append([F[f][(i+2)%3],F[f][i],F[g][(j+2)%3],F[f][(i+1)%3]]); K.append([(f,(i+2)%3),(f,i),(g,(j+2)%3),(f,(i+1)%3)])
    for f in np.where(~used)[0]: Q.append([*F[f],-1]); K.append([(f,0),(f,1),(f,2),(-1,-1)])
    return np.array(Q),np.array(K)
def cc(n,Q,crease=None,linear=False):
    """Catmull-Clark step. n vertices, Q polys (tri: last=-1). -> matrix (new,old), new quads"""
    Q=np.asarray(Q); d=Q[:,3]==Q[:,2]                  # a repeated last corner also means triangle
    if d.any(): Q=Q.copy(); Q[d,3]=-1
    T=Q[:,3]<0; m=np.where(T,3,4); nf=len(Q); fi=[];vi=[];w=[]
    for k in range(4):
        s=Q[:,k]>=0; fi.append(np.where(s)[0]); vi.append(Q[s,k]); w.append(1/m[s])
    Fm=sp.csr_matrix((np.concatenate(w),(np.concatenate(fi),np.concatenate(vi))),shape=(nf,n)) # face points
    A=[];B=[];FI=[];KI=[]
    for k in range(4):
        s=Q[:,k]>=0; nx=np.where(k+1<m,k+1,0); b=Q[np.arange(nf),nx]; A.append(Q[s,k]); B.append(b[s]); FI.append(np.where(s)[0]); KI.append(np.full(s.sum(),k))
    A=np.concatenate(A);B=np.concatenate(B);FI=np.concatenate(FI);KI=np.concatenate(KI); e=np.sort(np.stack([A,B],1),1); ue,inv,cnt=np.unique(e,axis=0,return_inverse=True,return_counts=True); inv=inv.ravel(); ne=len(ue)
    mid=sp.csr_matrix((np.full(2*ne,.5),(np.r_[np.arange(ne),np.arange(ne)],np.r_[ue[:,0],ue[:,1]])),shape=(ne,n)); EF=sp.csr_matrix((np.ones(len(inv)),(inv,FI)),shape=(ne,nf)); inner=cnt==2
    if crease is not None: inner=inner&~crease(ue)
    if linear: Em=mid; Vm=sp.identity(n,format='csr')
    else:
        D=sp.diags(np.where(inner,.5,1.)); Em=D@mid+sp.diags(np.where(inner,.25,0.))@EF@Fm
        val=np.bincount(ue.ravel(),minlength=n).astype(float); VE=sp.csr_matrix((np.ones(2*ne),(np.r_[ue[:,0],ue[:,1]],np.r_[np.arange(ne),np.arange(ne)])),shape=(n,ne)); nfv=np.bincount(Q[Q>=0],minlength=n).astype(float); VF=sp.csr_matrix((np.ones((Q>=0).sum()),(Q[Q>=0],np.where(Q>=0)[0])),shape=(n,nf))
        d=np.maximum(val,1); In=sp.diags(1/d)@(sp.diags(1/np.maximum(nfv,1))@VF@Fm+2*sp.diags(1/d)@VE@mid+sp.diags(d-3)@sp.identity(n))
        Bd=sp.csr_matrix((np.ones(2*(~inner).sum()),(np.r_[ue[~inner,0],ue[~inner,1]],np.r_[np.where(~inner)[0]]*1 if False else np.r_[np.where(~inner)[0],np.where(~inner)[0]])),shape=(n,ne)); bn=np.asarray(Bd.sum(1)).ravel()
        Cr=.5*sp.identity(n)+.5*sp.diags(1/np.maximum(bn,1))@Bd@mid; b=(bn==2).astype(float); corner=((bn>0)&(bn!=2)).astype(float); Vm=sp.diags((bn==0)*1.)@In+sp.diags(b)@Cr+sp.diags(corner)@sp.identity(n)
    M=sp.vstack([Vm,Em,Fm]).tocsr(); eid=np.full((nf,4),-1); eid[FI,KI]=inv; R=[]
    for k in range(4):
        s=np.where(Q[:,k]>=0)[0]; pk=np.where(k>0,k-1,m[s]-1); R.append(np.stack([Q[s,k],n+eid[s,k],n+ne+s,n+eid[s,pk]],1))
    return M,np.concatenate(R)
def tris(V,Q):
    """quads -> triangles along the shorter diagonal"""
    a=np.linalg.norm(V[Q[:,0]]-V[Q[:,2]],axis=1); b=np.linalg.norm(V[Q[:,1]]-V[Q[:,3]],axis=1); s=a<=b
    return np.concatenate([np.where(s[:,None],Q[:,[0,1,2]],Q[:,[0,1,3]]),np.where(s[:,None],Q[:,[0,2,3]],Q[:,[1,2,3]])])
def normals(V,F):
    N=np.zeros_like(V); n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
    for k in range(3):
        a=V[F[:,(k+1)%3]]-V[F[:,k]]; b=V[F[:,(k+2)%3]]-V[F[:,k]]; w=np.arccos(np.clip((a*b).sum(1)/np.maximum(np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1),1e-12),-1,1)); np.add.at(N,F[:,k],n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)*w[:,None])
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
