"""ears further to the front: in the drawing only the front view shows them; from the side they sat too far behind the eye. The ear goes forward as it is by D cm on the surface of the head,
the skin around it slides along on that surface, eye, cheek and jaw line keep their shape. D = 0 gives the old place. Used by skin4.py, tex_skin.py, skinmesh.py, extras2.py and export2.py"""
import numpy as np,trimesh,scipy.sparse as sp,scipy.sparse.linalg as sla
from sculpt import umbrella,fill,st
D=1.5; TURN=9.; OUT=.27      # forward (cm), largest turn (degrees), outwards so that the tip shows from the front as far out as in the drawing
def moved(X,Q,m,ear,d=D,log=True):
    if not d: return X
    from mesh2 import tris,normals
    n=len(X); L=umbrella(n,Q); mask=ear>.01
    for _ in range(1): mask=mask|(np.asarray(L@mask.astype(float))>.34)
    B=fill(X,L,mask); F=tris(B,Q); x,y,z=X.T; a=abs(x); near=(a>3.2)&(y>126)&(y<160); g=trimesh.Trimesh(B,F[near[F].all(1)],process=False)
    # how much every point goes along: all on the ear, nothing from the corner of the eye on, at the crown and on the neck
    r=np.sqrt((np.where(z>-1,(z+1)/5.6,(z+1)/7.5))**2+(np.where(y>143.6,(y-143.6)/7.5,(y-143.6)/6.8))**2); free=near&(r<1); on=ear>.35; A=sp.identity(n)-L; BB=(A.T@A).tocsr(); f=np.where(free&~on)[0]; c=np.where(on)[0]; t=np.zeros(n); t[c]=1.; t[f]=sla.splu(BB[f][:,f].tocsc()).solve(-(BB[f][:,c]@t[c])); t=np.clip(t,0,1)
    k=np.where(t>1e-4)[0]; P=B[k]+np.c_[0*k,0*k,d*t[k]]; q,_,_=trimesh.proximity.closest_point(g,P); q[:,1]=B[k,1]+.35*(q[:,1]-B[k,1]); q,_,_=trimesh.proximity.closest_point(g,q); Y=X.copy()
    # the ear turns with the surface it sits on
    N=normals(B,F); e=(ear>.5)&(x>0); c0=B[e].mean(0); n0=N[e].mean(0); s=np.linalg.norm(B-(c0+[0,0,d]),axis=1)<1.6; n1=N[s].mean(0); w=np.arctan2(n1[2],n1[0])-np.arctan2(n0[2],n0[0]); w=np.clip(w,-np.radians(TURN),np.radians(TURN)); o=(X-B)[k]; sg=np.sign(x[k]); C,S=np.cos(w),np.sin(w); ox,oz=o[:,0]*sg,o[:,2]; o=np.c_[(ox*C-oz*S)*sg,o[:,1],ox*S+oz*C]
    # the ear itself moves as one stiff piece (front and back of the thin shell must not come closer), only its foot blends into the skin
    R=(q-B[k])[(ear[k]>.5)&(x[k]>0)].mean(0)+[OUT,0,0]; v=X[k]*np.c_[sg,1+0*sg,1+0*sg]-c0; v=np.c_[v[:,0]*C-v[:,2]*S,v[:,1],v[:,0]*S+v[:,2]*C]+c0+R; v[:,0]*=sg; b=st(.08,.62,ear[k])[:,None]
    Y[k]=(1-b)*(q+o)+b*v; Y=.5*(Y+Y[m]*[-1,1,1])
    if log: u=(ear>.5)&(x>0); print('ear z',X[u][:,2].min().round(2),X[u][:,2].max().round(2),'->',Y[u][:,2].min().round(2),Y[u][:,2].max().round(2),'x to',X[u][:,0].max().round(2),'->',Y[u][:,0].max().round(2),'turned',np.degrees(w).round(1),'points moved',len(k),'eye corner side moved',np.linalg.norm((Y-X)[(z>4.6)],axis=1).max().round(4))
    return Y
