"""inside test of the new body on any set of points (voxels, flooded from outside)"""
import pickle,numpy as np
from scipy.ndimage import distance_transform_edt as edt, label, map_coordinates
_C={}
def grid(h=.4,lo=(-30.,60.,-24.),hi=(30.,143.,24.)):
    if 'g' in _C: return _C['g']
    M=pickle.load(open('../data/meshes.pkl','rb'))['body']; V,T=M['V'],M['T']; lo,hi=np.array(lo),np.array(hi); n=np.round((hi-lo)/h).astype(int)+1; s=np.zeros(n,bool); a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; m=17; B=np.array([(i,j,m-i-j) for i in range(m+1) for j in range(m+1-i)])/m
    for w in B: I=np.round((a*w[0]+b*w[1]+c*w[2]-lo)/h).astype(int); ok=((I>=0)&(I<n)).all(1); s[tuple(I[ok].T)]=True
    s[:,-1,:]=True; lab,k=label(~s); out=lab==lab[0,0,0]; sol=~out; d=(edt(~sol)-edt(sol)+np.where(sol,.5,-.5))*h; _C['g']=(d,lo,h); return _C['g']
def body_field():
    d,lo,h=grid()
    def f(P): c=((np.asarray(P,float)-lo)/h).T; cc=np.clip(c,0,np.array(d.shape)[:,None]-1); return map_coordinates(d,cc,order=1)+np.linalg.norm((c-cc)*h,axis=0)
    return f
