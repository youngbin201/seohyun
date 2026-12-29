"""unwrapping tools: chart vertices from per-corner coordinates, area aware ARAP flattening, simple packing"""
import numpy as np,scipy.sparse as sp
from scipy.sparse.linalg import factorized
def chart(Q,key,c0):
    """Q (n,4) vertex ids, key (n,4) integer that separates the two sides of a seam, c0 (n,4,2) start coordinates -> ids (n,4), vertex of every chart point, start coordinates"""
    k=np.stack([Q.ravel(),key.ravel()],1); u,first,inv=np.unique(k,axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); n=np.bincount(inv); uv=np.stack([np.bincount(inv,c0.reshape(-1,2)[:,a])/n for a in (0,1)],1); return inv.reshape(Q.shape),u[:,0],uv
def quads2tri(Q): return np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]]
def arap(P,T,uv,it=40,scale=None,pin=None):
    """P (n,3) positions of the chart points, T triangles, uv start; scale = wanted size factor per point"""
    n=len(P); a,b,c=P[T[:,0]],P[T[:,1]],P[T[:,2]]; e1=b-a; e2=c-a; l=np.linalg.norm(e1,axis=1); x=e1/np.maximum(l,1e-9)[:,None]; N=np.cross(e1,e2); A2=np.linalg.norm(N,axis=1); N/=np.maximum(A2,1e-9)[:,None]; y=np.cross(N,x)
    L=np.stack([np.zeros((len(T),2)),np.stack([l,0*l],1),np.stack([(e2*x).sum(1),(e2*y).sum(1)],1)],1)   # triangles laid flat
    if scale is not None: L=L*np.asarray(scale)[T].mean(1)[:,None,None]
    w=np.zeros((len(T),3))
    for k in range(3):
        i,j,o=k,(k+1)%3,(k+2)%3; u=L[:,i]-L[:,o]; v=L[:,j]-L[:,o]; cr=np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0]); w[:,k]=np.clip((u*v).sum(1)/np.maximum(cr,1e-9),.02,8)   # cot of the angle opposite to edge k (i-j)
    I=[];Jj=[];S=[]
    for k in range(3): i,j=T[:,k],T[:,(k+1)%3]; I+=[i,j,i,j]; Jj+=[j,i,i,j]; S+=[-w[:,k],-w[:,k],w[:,k],w[:,k]]
    M=sp.coo_matrix((np.concatenate(S),(np.concatenate(I),np.concatenate(Jj))),shape=(n,n)).tocsc(); pin=np.array([0]) if pin is None else np.asarray(pin); M=M+sp.coo_matrix((np.full(len(pin),1e-3),(pin,pin)),shape=(n,n)).tocsc(); f=factorized(M+sp.eye(n)*1e-9)
    # orientation of the start must agree with the triangles
    s0=lambda uv:np.sign(((uv[T[:,1]]-uv[T[:,0]])[:,0]*(uv[T[:,2]]-uv[T[:,0]])[:,1]-(uv[T[:,1]]-uv[T[:,0]])[:,1]*(uv[T[:,2]]-uv[T[:,0]])[:,0]).sum())
    uv=uv.copy()
    if s0(uv)<0: uv[:,0]*=-1
    for _ in range(it):
        C=np.zeros((len(T),2,2))
        for k in range(3): i,j=k,(k+1)%3; C+=w[:,k,None,None]*np.einsum('na,nb->nab',uv[T[:,i]]-uv[T[:,j]],L[:,i]-L[:,j])
        U,_,Vt=np.linalg.svd(C); d=np.linalg.det(U@Vt); U[:,:,1]*=np.sign(d)[:,None]; R=U@Vt; b=np.zeros((n,2))
        for k in range(3):
            i,j=k,(k+1)%3; e=w[:,k,None]*np.einsum('nab,nb->na',R,L[:,i]-L[:,j])
            for a_ in (0,1): b[:,a_]+=np.bincount(T[:,i],e[:,a_],n)-np.bincount(T[:,j],e[:,a_],n)
        b[pin]+=1e-3*uv[pin]; uv=np.stack([f(b[:,0]),f(b[:,1])],1)
    return uv
def quality(P,T,uv,scale=None):
    """singular values of the map surface -> sheet (1 = true size) and number of flipped triangles"""
    a,b,c=P[T[:,0]],P[T[:,1]],P[T[:,2]]; e1=b-a; e2=c-a; l=np.linalg.norm(e1,axis=1); x=e1/np.maximum(l,1e-9)[:,None]; N=np.cross(e1,e2); N/=np.maximum(np.linalg.norm(N,axis=1),1e-9)[:,None]; y=np.cross(N,x); D=np.stack([np.stack([l,(e2*x).sum(1)],-1),np.stack([0*l,(e2*y).sum(1)],-1)],1); E=np.stack([uv[T[:,1]]-uv[T[:,0]],uv[T[:,2]]-uv[T[:,0]]],-1); J=E@np.linalg.inv(D+1e-12*np.eye(2)); s=np.linalg.svd(J,compute_uv=False); return s,(np.linalg.det(J)<=0).sum()
def upright(uv,P,up=(0,1,0)):
    """turn a chart so that the given direction points up"""
    g=np.linalg.lstsq(np.c_[uv,np.ones(len(uv))],P@np.asarray(up,float),rcond=None)[0][:2]; a=np.arctan2(g[0],g[1]); R=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]]); return uv@R.T
def pack(boxes,W,gap):
    """shelf packing of (w,h) boxes into a sheet of width W, returns offsets and the height used"""
    o=sorted(range(len(boxes)),key=lambda i:-boxes[i][1]); x=y=h=gap; pos=[None]*len(boxes); x=gap; y=gap; h=0
    for i in o:
        w,b=boxes[i]
        if x+w+gap>W: x=gap; y+=h+gap; h=0
        pos[i]=(x,y); x+=w+gap; h=max(h,b)
    return pos,y+h+gap
def bitpack(charts,W,gap,res=3,rots=(0,1,2,3),Hmax=400):
    """bitmap packing: charts = list of (uv (n,2), ids (m,4) or triangles); returns moved uv's and the height used (all in cm)"""
    import cv2; from scipy.signal import fftconvolve
    occ=np.zeros((int(Hmax*res),int(W*res)),np.float32); out=[None]*len(charts); area=[-np.prod(np.ptp(c[0],axis=0)) for c in charts]; g=int(np.ceil(gap*res)); top=0
    for i in np.argsort(area):
        uv,ids=charts[i][0],charts[i][1]; rr=charts[i][2] if len(charts[i])>2 else rots; best=None
        for r in rr:
            a=r*np.pi/2; R=np.round(np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])); p=uv@R.T; lo=p.min(0); p=p-lo; w,h=np.ceil(np.ptp(p,axis=0)*res).astype(int)+2*g+2
            if w>occ.shape[1]: continue
            m=np.zeros((h,w),np.uint8); q=p*res+g+1; cv2.fillPoly(m,[np.round(q[f]*16).astype(np.int32) for f in ids],1,cv2.LINE_8,4); m=cv2.dilate(m,np.ones((2*g+1,2*g+1),np.uint8)).astype(np.float32); lim=min(occ.shape[0],top+h+2); s=fftconvolve(occ[:lim],m[::-1,::-1],mode='valid'); ok=s<.5
            if not ok.any(): continue
            yy,xx=np.where(ok); c=yy+h; cost=np.maximum(c,top)*1000+yy*2+xx*.5; k=cost.argmin()
            if best is None or cost[k]<best[0]: best=(cost[k],yy[k],xx[k],m,p,h,w)
        _,y,x,m,p,h,w=best; occ[y:y+h,x:x+w]=np.maximum(occ[y:y+h,x:x+w],m); top=max(top,y+h); out[i]=p+[(x+g+1)/res,(y+g+1)/res]
    return out,top/res
