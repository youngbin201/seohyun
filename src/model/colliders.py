"""Small signed distance grids of the torso for the hair and draw-cord physics (space of the upperChest joint, rest pose).
The dressed one has the open hood filled in, so that long hair lies over the hood instead of falling into it."""
import tools,pickle,json,sys,numpy as np
from scipy.ndimage import distance_transform_edt as edt, label, gaussian_filter
from scipy.spatial import ConvexHull, Delaunay
from fields import body_field
LO=np.array([-30.,90.,-30.]); HI=np.array([30.,150.,27.]); H=1.5; K=2
def grid(h): ax=[np.arange(LO[k],HI[k]+1e-6,h) for k in range(3)]; return ax,np.stack(np.meshgrid(*ax,indexing='ij'),-1)
def sdf(sol,h): return (edt(~sol)-edt(sol)+np.where(sol,.5,-.5))*h
def fill_hood(s,ax,P):
    """slice by slice (constant x): everything behind the neck and under the line neck - hood rim - back becomes solid"""
    y,z=ax[1],ax[2]; Y,Z=np.meshgrid(y,z,indexing='ij'); out=s.copy(); w=np.zeros(len(ax[0]))
    for i,x in enumerate(ax[0]):
        q=P[(abs(P[:,0]-x)<1.2)&(P[:,2]<-3)&(P[:,1]>104)][:,1:]; 
        if len(q)<12 or q[:,0].max()<126: continue
        neck=np.array([[136.5,-3.],[104.,-3.]]) if abs(x)<7 else np.array([[min(136.5-(abs(x)-7)*1.1,q[:,0].max()),-3.],[104.,-3.]]); d=Delaunay(np.vstack([q,neck])[ConvexHull(np.vstack([q,neck])).vertices]); out[i]|=(d.find_simplex(np.stack([Y,Z],-1).reshape(-1,2))>=0).reshape(Y.shape)
    return out
if __name__=='__main__':
    h=H/K; ax,G=grid(h); B=body_field(); b=B(G.reshape(-1,3)).reshape(G.shape[:3]); body=(b<0)&(G[...,1]<139)&(abs(G[...,0])<19.5-np.clip(124-G[...,1],0,9)*.55); M=pickle.load(open('hoodmesh.pkl','rb')); T=M['F'][(M['part'][M['F']]<7).all(1)]; V=M['V']; P=np.vstack([V[T].mean(1),V[T[:,0]],(V[T[:,0]]+V[T[:,1]])/2,(V[T[:,1]]+V[T[:,2]])/2]); P=P[(P[:,1]<149)&(P[:,1]>91)]; P=P[abs(P[:,0])<19.5-np.clip(124-P[:,1],0,9)*.45]
    s=np.zeros(body.shape,bool); I=np.round((P-LO)/h).astype(int); ok=((I>=0)&(I<s.shape)).all(1); s[tuple(I[ok].T)]=True; sol=s|body; r=3.4; cl=edt(~sol)*h<r; cl=edt(cl)*h>r; sol=sol|cl; sol=fill_hood(sol,ax,P); lab,n=label(~sol); out=lab==lab[0,-1,0]; sol=~out; D=sdf(sol,h); U=sdf(body,h); D=np.minimum(D,U); D=np.where(G[...,2]<-2,gaussian_filter(D,1.6),D)
    A=[a[::K,::K,::K] for a in (U,D)]; print('grid',A[0].shape,'dressed volume l',(A[1]<0).sum()*H**3/1000,'body',(A[0]<0).sum()*H**3/1000); np.concatenate([np.clip(np.round(a.transpose(2,1,0)*12),-127,127).astype(np.int8).ravel() for a in A]).tofile('../data/collider.bin'); J=pickle.load(open('../data/skin.pkl','rb'))['joints']['upperChest']; c=dict(dim=list(A[0].shape),lo=[float(x) for x in (LO-J)],h=H,scale=12); json.dump(c,open('../data/collider.json','w')); from pack import pack; pack(open('../data/collider.bin','rb').read(),'../../viewer/assets/collider.json','int8 distance grids, body then dressed',**c)
    np.savez('../data/collider.npz',U=U,D=D,h=h,LO=LO)
    if len(sys.argv)>1:
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; h_=pickle.load(open('../data/hair.pkl','rb')); from body import to_body
        F,a=plt.subplots(1,4,figsize=(20,8))
        for k,x in enumerate((0,6,11,15)):
            i=int((x-LO[0])/h); a[k].contourf(ax[2],ax[1],D[i],levels=[-50,0,1.5,50],colors=['#c8b','#edc','#fff']); q=P[abs(P[:,0]-x)<.6]; a[k].plot(q[:,2],q[:,1],'k.',ms=1); b_=[l for l in h_['H'] if l['grp']=='back']; pts=np.vstack([to_body(l['c']) for l in b_]); q=pts[abs(pts[:,0]-x)<1]; a[k].plot(q[:,2],q[:,1],'b.',ms=1); a[k].set_title(f'x={x}'); a[k].set_aspect('equal'); a[k].set_xlim(-30,20); a[k].set_ylim(100,150)
        plt.savefig(sys.argv[1],dpi=60)
