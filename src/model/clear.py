"""distance of cloth points to the body surface (cm, + outside)"""
import tools, pickle, numpy as np
from mesh2 import *
from scipy.spatial import cKDTree
def surface(X,Q,k=2):
    q=Q; V=X
    for _ in range(k): M,q=cc(len(V),q); V=M@V
    F=tris(V,q); return V,normals(V,F)
class Body:
    def __init__(s,X,Q,sel=None): s.V,s.N=surface(X,Q); s.V,s.N=(s.V,s.N) if sel is None else (s.V[sel(s.V)],s.N[sel(s.V)]); s.T=cKDTree(s.V)
    def __call__(s,P,k=6):
        d,j=s.T.query(P,k=k); w=1/np.maximum(d,1e-3)**2; w/=w.sum(1,keepdims=True); e=P[:,None]-s.V[j]; return ((e*s.N[j]).sum(-1)*w).sum(1),s.N[j[:,0]]
if __name__=='__main__':
    H=pickle.load(open('hoodmesh.pkl','rb')); new=pickle.load(open('fig3.pkl','rb')); old=pickle.load(open('../start/skin3_boxy.pkl','rb')); Q=new['Q']; A,B=Body(old['X'],Q),Body(new['X'],Q); P=H['V']; a,_=A(P); b,_=B(P); x,y,z=P.T; ax=abs(x)
    for nm,k in (('body front',H['part']==0),('body back',H['part']==1),('sleeve',np.isin(H['part'],(2,3))),('hood',np.isin(H['part'],(4,5)))):
        print(nm,'closest old/new',a[k].min().round(2),b[k].min().round(2),'points inside old/new',(a[k]<0).sum(),(b[k]<0).sum())
        for lo,hi in ((82,90),(90,98),(98,106),(106,112),(112,118),(118,122),(122,126),(126,135)):
            q=k&(y>=lo)&(y<hi)
            if q.any(): i=np.where(q)[0][b[q].argmin()]; print('  y',lo,hi,'old',a[q].min().round(2),np.median(a[q]).round(2),'new',b[q].min().round(2),np.median(b[q]).round(2),'worst at',P[i].round(1),'inside',(b[q]<0).sum())
