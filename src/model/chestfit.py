"""the front of the hoodie laid over the new figure: depth only (the drawn outline stays), folds kept, one displacement field for shell, edges, hood and lining"""
import pickle,numpy as np; from scipy.spatial import ConvexHull,cKDTree; from scipy.ndimage import gaussian_filter as gf,maximum_filter as mx; from scipy.interpolate import RegularGridInterpolator as RGI
from clear import surface,Body; from sculpt import st
GX=np.arange(-17,17.1,.5); GY_=np.arange(78,134.1,.5)
def drape(V):
    """depth of a cloth lying across the front, slice by slice"""
    o=np.zeros((len(GX),len(GY_)))
    for j,y in enumerate(GY_):
        p=V[(abs(V[:,1]-y)<.55)&(abs(V[:,0])<15.5)][:,[0,2]]; h=p[ConvexHull(p).vertices]; h=h[h[:,1]>h[:,1].min()+1e-6]; i=np.argsort(h[:,0]); a,b=p[p[:,0].argmin()],p[p[:,0].argmax()]; L=np.array([a]+[q for q in h[i] if q[1]>a[1]+(b[1]-a[1])*(q[0]-a[0])/max(b[0]-a[0],1e-6)+1e-6]+[b]); o[:,j]=np.interp(GX,L[:,0],L[:,1])
    return gf(tent(o),(1.2,1.2))
def tent(o,k=.85):
    """thick cloth does not follow the hollow between shoulder and chest: from the seam of the shoulder down to the foremost place it hangs nearly straight"""
    e=o.copy(); c=o[abs(GX)<8].max(0); a=int(np.argmax(np.where((GY_>104)&(GY_<120),c,-99))); b=int(np.searchsorted(GY_,130.))
    for i in range(len(GX)):
        z=o[i,a:b+1]; y=GY_[a:b+1]; h=[]
        for p in zip(y,z):      # upper hull of the column
            while len(h)>1 and (h[-1][1]-h[-2][1])*(p[0]-h[-2][0])<=(p[1]-h[-2][1])*(h[-1][0]-h[-2][0]): h.pop()
            h.append(p)
        h=np.array(h); e[i,a:b+1]=z+(np.interp(y,h[:,0],h[:,1])-z)*k
    return e
def hang(o):
    """below the foremost place the cloth falls by its own weight: it leaves the body there and comes back to it only slowly, without a corner"""
    e=o.copy(); k=(GY_>106)&(GY_<118)
    for i in range(len(GX)):
        j=np.where(k)[0][o[i,k].argmax()]; d=np.maximum(GY_[j]-GY_,0.); h=o[i,j]-(2.9*(1-np.exp(-d/6.))+.045*d); q=d>0; e[i,q]=np.maximum(o[i,q],h[q])
    return gf(e,(1.4,1.6))
def field(P,front,new,old,wa,Q):
    trunk=lambda X:(lambda V,w:V[w<.4])(surface(X,Q)[0],np.asarray(up(wa,Q)))
    A,B=drape(trunk(old)),hang(drape(trunk(new))); T=P[front]; G=np.stack(np.meshgrid(GX,GY_,indexing='ij'),-1).reshape(-1,2); t=cKDTree(T[:,:2]); d,i=t.query(G,k=24); w=np.exp(-(d/1.3)**2)+1e-9; Z=((T[i,2]*w).sum(1)/w.sum(1)).reshape(A.shape); far=(d[:,0]>1.5).reshape(A.shape)
    y=GY_[None]; gmax=np.interp(y,[84,90,96,101,105,108,110.5,113,118,122,125,134],[.8,.7,.6,.6,.7,.8,.9,.95,.95,1.0,1.1,1.4]); gmin=np.interp(y,[84,100,110,118,124,134],[.3,.4,.7,.7,.6,.45]); g=np.clip(Z-A,gmin,gmax); dz=B+g-Z; dz[far]=0
    # carried on over the open neck from the nearest cloth
    if far.any(): from scipy.ndimage import distance_transform_edt as ed; ix=ed(far,return_distances=False,return_indices=True); dz=dz[tuple(ix)]
    dz=gf(dz,(1.6,1.6)); fx=st(15.,10.5,abs(GX))[:,None]; return RGI((GX,GY_),dz*fx,bounds_error=False,fill_value=0.)
def up(wa,Q):
    from mesh2 import cc
    q=Q; w=np.asarray(wa,float)
    for _ in range(2): M,q=cc(len(w),q); w=M@w
    return w
def apply(m):
    new=pickle.load(open('fig3.pkl','rb')); old=pickle.load(open('b3.pkl','rb')); Q=new['Q']; V=m['V'].copy(); fr=(m['part']==0); on=~np.isin(m['part'],(7,8)); f=field(V,fr,new['X'],old['X'],new['wa'],Q); w=st(-1.5,3.5,V[:,2])*on; V[:,2]+=f(V[:,:2])*w
    B=Body(new['X'],Q); near=on&(V[:,2]>-1.5)&(abs(V[:,0])<15.5)&(V[:,1]>80)&np.isin(m['part'],(0,4,5,6))
    for it in range(5):
        i=np.where(near)[0]; g,n=B(V[i]); want=np.where(m['part'][i]==0,.42,.30); s=np.maximum(want-g,0)*(g>-5); need=s>0
        if not need.any(): break
        # a push spreads softly and moves every layer above the same spot
        t=cKDTree(V[i[need]]); D=n[need]*s[need][:,None]; d,j=t.query(V[i],k=min(12,need.sum())); d=d.reshape(len(i),-1); j=j.reshape(len(i),-1); a=np.exp(-(d/1.1)**2); V[i]+=(D[j]*a[...,None]).sum(1)/np.maximum(a.sum(1),1.)[:,None]
    # seat and hips: cloth and skin move apart there, the hem keeps clear of the shorts
    low=on&(V[:,1]<100)&np.isin(m['part'],(0,1,6))&((abs(V[:,0])<18.5)&(V[:,1]>79)); i=np.where(low)[0]
    for it in range(6):
        g,n=B(V[i]); y,z=V[i][:,1],V[i][:,2]; want=(1.15+.95*st(2.,-4.,z))*st(99,93,y); n=n*[1,0,1]; n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-6); s=np.maximum(want-g,0)*(g>-3); need=s>.02
        if not need.any(): break
        t=cKDTree(V[i[need]]); D=n[need]*s[need][:,None]; d,j=t.query(V[i],k=min(12,need.sum())); d=d.reshape(len(i),-1); j=j.reshape(len(i),-1); a=np.exp(-(d/1.6)**2); V[i]+=(D[j]*a[...,None]).sum(1)/np.maximum(a.sum(1),1.)[:,None]
    g,_=B(V[i]); print('hem and seat: closest',g.min().round(2))
    g,_=B(V[fr]); y=V[fr][:,1]; print('front of the hoodie over the body: closest',g.min().round(2),'inside',(g<0).sum(),[(int(a),np.median(g[(y>=a)&(y<a+4)]).round(1),V[fr][(y>=a)&(y<a+4)][:,2].max().round(1)) for a in range(84,126,4)]); return V
