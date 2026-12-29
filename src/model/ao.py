"""ambient occlusion and coverage with embree rays (cm)"""
import numpy as np
unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
class Rays:
    def __init__(s,ms):
        from embreex import rtcore_scene; from embreex.mesh_construction import TriangleMesh
        s.sc=rtcore_scene.EmbreeScene(); P=np.vstack([np.asarray(m['V'])[m['F']] for m in ms]).astype(np.float32); s.m=TriangleMesh(s.sc,P)
    def dist(s,O,D): return s.sc.run(O.astype(np.float32),D.astype(np.float32),dists=np.full(len(O),1e6,np.float32),query='DISTANCE')
def sphere(n):
    i=np.arange(n)+.5; z=1-2*i/n; p=i*np.pi*(3-5**.5); r=np.sqrt(1-z*z); return np.stack([r*np.cos(p),r*np.sin(p),z],1)
def occl(V,N,scenes,n=64,eps=.10,tau=10.,chunk=60000):
    """cosine weighted visibility: first scene alone, then the ratio with every further scene added"""
    S=sphere(n); out=np.zeros((len(V),len(scenes)))
    for a in range(0,len(V),max(1,chunk//n)):
        v,m=V[a:a+chunk//n],N[a:a+chunk//n]; D=unit(m[:,None]+S[None]*.999); O=np.repeat((v+m*eps)[:,None],n,1); d=D.reshape(-1,3); o=O.reshape(-1,3); vis=[1-np.exp(-np.minimum(sc.dist(o,d),1e5)/tau).reshape(-1,n) for sc in scenes]; b=vis[0]; mb=b.mean(1); out[a:a+chunk//n,0]=mb
        for i,q in enumerate(vis[1:],1): out[a:a+chunk//n,i]=(b*q).mean(1)/np.maximum(mb,1e-3)
    return out
def coverage(V,N,scene,n=48,far=30.):
    S=sphere(n); c=np.zeros(len(V))
    for a in range(0,len(V),1500): v,m=V[a:a+1500],N[a:a+1500]; D=unit(m[:,None]+S[None]*.98); O=np.repeat((v+m*.02)[:,None],n,1); c[a:a+1500]=(scene.dist(O.reshape(-1,3),D.reshape(-1,3))<far).reshape(-1,n).mean(1)
    return c
def smooth(V,F,a,it=6,lam=.5):
    import scipy.sparse as sp
    n=len(V); e=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1),axis=0); A=sp.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); A=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
    for _ in range(it): a=a+(A@a-a)*lam
    return a
