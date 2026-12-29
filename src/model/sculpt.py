"""small sculpting kit: cotangent smoothing, falloff masks, ARAP bending"""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla
st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def edges(F): e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); return np.unique(np.sort(e,1),axis=0)
def umbrella(n,Q):
    """neighbour averaging over the quad edges only (no diagonals)"""
    e=[]; 
    for k in range(4):
        a=Q[:,k]; b=Q[:,(k+1)%4]; t=Q[:,3]<0
        b=np.where(t&(k==2),Q[:,0],b); ok=(a>=0)&(b>=0); e.append(np.stack([a[ok],b[ok]],1))
    e=np.unique(np.sort(np.concatenate(e),1),axis=0); A=sp.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); return sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
def relax(P,L,w,it=10,lam=.5,taubin=False):
    P=P.copy(); w=np.broadcast_to(np.asarray(w,float),(len(P),))[:,None]
    for i in range(it):
        P+=(L@P-P)*lam*w
        if taubin: P-=(L@P-P)*lam*1.04*w
    return P
def cot(V,F):
    n=len(V); I=[];J=[];W=[]
    for k in range(3):
        i,j,o=F[:,(k+1)%3],F[:,(k+2)%3],F[:,k]; a,b=V[i]-V[o],V[j]-V[o]; c=(a*b).sum(1)/np.maximum(np.linalg.norm(np.cross(a,b),axis=1),1e-9); c=np.clip(c,.02,20)/2; I+=[i,j];J+=[j,i];W+=[c,c]
    return sp.coo_matrix((np.concatenate(W),(np.concatenate(I),np.concatenate(J))),shape=(n,n)).tocsr()
def bend(V,F,fixed,target,it=30,alpha=.0,init=None,soft=None):
    """ARAP: fixed = index array, target = their new positions. alpha: smooth rotations. returns the bent shape"""
    n=len(V); C=cot(V,F); L=sp.diags(np.asarray(C.sum(1)).ravel())-C; fr=np.ones(n,bool); fr[fixed]=False; fi=np.where(fr)[0]; Lff=L[fi][:,fi].tocsc(); Lfc=L[fi][:,fixed]; lu=sla.splu(Lff); X=(V if init is None else init).copy(); X[fixed]=target
    C=C.tocoo(); i,j,w=C.row,C.col,C.data; e0=V[i]-V[j]; A=np.sqrt(np.linalg.norm(V.max(0)-V.min(0)))
    U=sp.csr_matrix((w,(i,j)),shape=(n,n)); dg=np.asarray(U.sum(1)).ravel(); R=np.tile(np.eye(3),(n,1,1))
    for k in range(it):
        e1=X[i]-X[j]; S=np.zeros((n,3,3)); m=w[:,None,None]*e0[:,:,None]*e1[:,None,:]
        for a in range(3):
            for b in range(3): S[:,a,b]=np.bincount(i,m[:,a,b],n)
        if alpha: RA=(U@R.reshape(n,9)).reshape(n,3,3); S=S+alpha*RA.transpose(0,2,1)*1.0
        u,s,vt=np.linalg.svd(S); d=np.linalg.det(np.einsum('nij,njk->nik',vt.transpose(0,2,1),u.transpose(0,2,1))); D=np.tile(np.eye(3),(n,1,1)); D[:,2,2]=np.sign(d); R=np.einsum('nji,njk,nlk->nil',vt,D,u)
        b=np.einsum('e,eab,eb->ea',w*.5,R[i]+R[j],e0); B=np.stack([np.bincount(i,b[:,a],n) for a in range(3)],1); rhs=B[fi]-Lfc@X[fixed]; X[fi]=np.stack([lu.solve(rhs[:,a]) for a in range(3)],1)
    return X,R
def rotz(t): c,s=np.cos(t),np.sin(t); return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
def rotx(t): c,s=np.cos(t),np.sin(t); return np.array([[1.,0,0],[0,c,-s],[0,s,c]])
def roty(t): c,s=np.cos(t),np.sin(t); return np.array([[c,0,s],[0,1.,0],[-s,0,c]])

def fill(P,L,mask,k=2):
    """replace the masked patch by the smoothest surface through its surroundings (bi-Laplacian)"""
    n=len(P); A=sp.identity(n)-L; B=(A.T@A).tocsr() if k==2 else A; f=np.where(mask)[0]; c=np.where(~mask)[0]; X=P.copy(); lu=sla.splu(B[f][:,f].tocsc()); r=-(B[f][:,c]@P[c]); X[f]=np.stack([lu.solve(r[:,a]) for a in range(3)],1); return X
def soft(P,X,w): return P+(X-P)*np.asarray(w)[:,None]

def dome(P,F,mask,ax=2):
    """height over a plane becomes the smoothest function through its surroundings; independent of how dense the mesh is"""
    q=[a for a in range(3) if a!=ax]; H=np.c_[P[:,q],np.zeros(len(P))]; n=len(P); m2=np.zeros(n,bool); m2[F[mask[F].any(1)]]=True; t=m2[F].any(1); G=F[t]; C=cot(H,G); D=np.asarray(C.sum(1)).ravel(); L=sp.diags(D)-C; a=np.zeros(n); ar=np.linalg.norm(np.cross(H[G[:,1]]-H[G[:,0]],H[G[:,2]]-H[G[:,0]]),axis=1)/6
    for k in range(3): np.add.at(a,G[:,k],ar)
    B=(L.T@sp.diags(1/np.maximum(a,1e-6))@L).tocsr(); f=np.where(mask)[0]; c=np.where(~mask)[0]; X=P.copy(); X[f,ax]=sla.spsolve(B[f][:,f].tocsc(),-(B[f][:,c]@P[c,ax])); return X

class Pull:
    """smooth displacement field over a mesh with given values at some points (bi-Laplacian, geometry aware)"""
    def __init__(s,V,F,known,grad=0.):
        n=len(V); C=cot(V,F); L=sp.diags(np.asarray(C.sum(1)).ravel())-C; a=np.zeros(n); ar=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/6
        for k in range(3): np.add.at(a,F[:,k],ar)
        B=(L.T@sp.diags(1/np.maximum(a,1e-6))@L+grad*L).tocsr(); s.known=np.asarray(known); m=np.ones(n,bool); m[s.known]=False; s.f=np.where(m)[0]; s.lu=sla.splu(B[s.f][:,s.f].tocsc()); s.Bc=B[s.f][:,s.known]; s.n=n
    def __call__(s,val):
        val=np.asarray(val,float); val=val[:,None] if val.ndim==1 else val; D=np.zeros((s.n,val.shape[1])); D[s.known]=val; r=-(s.Bc@val); D[s.f]=np.stack([s.lu.solve(np.asarray(r[:,k]).ravel()) for k in range(val.shape[1])],1); return D

def fair(P,F,ell,pin=()):
    """smooth a surface along itself; ell: length scale per vertex (cm) - dents much smaller than it vanish, larger forms stay; pin: these stay exactly"""
    n=len(P); C=cot(P,F); L=sp.diags(np.asarray(C.sum(1)).ravel())-C; a=np.zeros(n); ar=np.linalg.norm(np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]),axis=1)/6
    for k in range(3): np.add.at(a,F[:,k],ar)
    a=np.maximum(a,1e-5); E=sp.diags(np.asarray(ell,float)**2)@L; A=(E.T@sp.diags(1/a)@E+sp.diags(a)).tocsr(); m=np.ones(n,bool); m[np.asarray(pin,int)]=False; f=np.where(m)[0]; c=np.where(~m)[0]; lu=sla.splu(A[f][:,f].tocsc()); X=P.copy(); rhs=a[f,None]*P[f]-A[f][:,c]@P[c]; X[f]=np.stack([lu.solve(rhs[:,k]) for k in range(3)],1); return X
