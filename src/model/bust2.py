"""the bust as a soft volume that hangs: a skin filled with something heavy, held by the chest wall (cm, A-pose).
Rest state of a membrane: curvature * tension = pressure, and the pressure grows downwards - so the upper side is pulled straight, the weight gathers below and turns back under in a fold.
Towards collar bone and arm pit the skin is held by a soft bedding (no edge there), at the side and below the hold is firm"""
from fig2 import *
import scipy.sparse as sp, scipy.sparse.linalg as sla
from scipy.interpolate import CubicSpline
# footprint on the ribs: direction seen from the middle of the chest (degrees from the front), height, width of the soft hold there
FP=np.array([(33,126.8,6.),(48,126.3,6.),(61,124.8,5.),(70,121.6,3.2),(67,118.8,2.),(58,115.3,1.2),(45,113.3,.8),(27,113.0,.85),(13,115.3,1.1),(10,119.5,2.4),(17,123.9,4.6)])   # the outer upper corner runs on into the arm pit
PA=dict(tip=13.9,rho=.023,med=.25,K=3.0,it=70,dt=6.,vol=320.,gain=30.)
def az(P): return np.degrees(np.arctan2(P[:,0],P[:,2]+1.5))
def foot():
    t=np.linspace(0,1,len(FP)+1); c=CubicSpline(t,np.r_[FP,FP[:1]],bc_type='periodic')(np.linspace(0,1,400,endpoint=False)); return c
def hold(P):
    """0 inside the footprint .. 1 held, for points on her left side"""
    c=foot(); q=np.c_[az(P)*.145,P[:,1]]; b=np.c_[c[:,0]*.145,c[:,1]]; e=np.roll(b,-1,0)-b; d=q[:,None]-b[None]; t=np.clip((d*e).sum(-1)/(e*e).sum(-1),0,1); r=np.linalg.norm(d-t[...,None]*e,axis=-1); j=r.argmin(1); dist=r[np.arange(len(q)),j]
    from matplotlib.path import Path
    ins=Path(b).contains_points(q); s=np.where(ins,-dist,dist); w=c[j,2]; return st(-.45,.55,s/w),s
def hang2(X,Q,m,wa,p=PA,log=True):
    n=len(X); F=tris(X,Q); W=X.copy(); left=(X[:,0]>=-1e-6); k=left&(X[:,1]>100)&(X[:,1]<131)&(X[:,2]>-4)&(wa<.6); h=np.ones(n); s=np.full(n,9.); h[k],s[k]=hold(X[k]); fr=k&(h<.9999)&(X[:,0]>.05); f=np.where(fr)[0]; use=fr[F].any(1); G=F[use]; pin=np.setdiff1d(np.unique(G),f); ids=np.r_[f,pin]; ix=np.full(n,-1); ix[ids]=np.arange(len(ids)); G=ix[G]; Y=X[ids].copy(); nf=len(f); hf=h[f]; Kf=p['K']*hf**2/np.maximum(1.02-hf,.02); wall=Y.copy(); c=np.array([6.3,114.,0]); N0=normals(Y,G)
    Y[:nf]+=N0[:nf]*(1-hf)[:,None]*1.5; p0=.2; vt=None; U=umbrella(n,Q)[f][:,ids]; g=np.array([-p['med'],-1.,0])
    for it in range(p['it']):
        C=cot(Y,G); L=sp.diags(np.asarray(C.sum(1)).ravel())-C; ar=np.linalg.norm(np.cross(Y[G[:,1]]-Y[G[:,0]],Y[G[:,2]]-Y[G[:,0]]),axis=1)/6; a=np.zeros(len(Y)); [np.add.at(a,G[:,j],ar) for j in range(3)]; a=np.maximum(a,1e-4); N=normals(Y,G); pr=np.maximum(p0+p['rho']*((Y-c)@g),0.); dt=p['dt']
        A=sp.diags(a[:nf]*(1+dt*Kf))+dt*L[:nf][:,:nf]; base=np.maximum(p['rho']*((Y-c)@g)+.25,0)-.25; r0=a[:nf,None]*(Y[:nf]+dt*base[:nf,None]*N[:nf]+dt*Kf[:,None]*wall[:nf])-dt*(L[:nf][:,nf:]@Y[nf:]); r1=a[:nf,None]*dt*N[:nf]*(1-hf)[:,None]; lu=sla.splu(A.tocsc()); Za=np.stack([lu.solve(r0[:,j]) for j in range(3)],1); Zb=np.stack([lu.solve(r1[:,j]) for j in range(3)],1)
        gv=a[:nf,None]*N[:nf]; T_=wall[G]; vol=lambda P:(np.einsum('ij,ij->i',P[G[:,0]],np.cross(P[G[:,1]],P[G[:,2]])).sum()-np.einsum('ij,ij->i',T_[:,0],np.cross(T_[:,1],T_[:,2])).sum())/6; V=vol(Y); Vt=p['vol']*st(0,.5,(it+1)/p['it']) if vt is None else vt; p0=(Vt-V-(gv*(Za-Y[:nf])).sum())/(gv*Zb).sum(); Z=Za+p0*Zb; Z[:,0]=np.maximum(Z[:,0],.12)
        M=np.asarray(U@np.r_[Z,Y[nf:]])-Z; M-=(M*N[:nf]).sum(1,keepdims=True)*N[:nf]; Z+=.35*M*(1-hf)[:,None]; mv=np.linalg.norm(Z-Y[:nf],axis=1).max(); Y[:nf]=Z
        if it>p['it']*.55: vt=(Vt if vt is None else vt)+p['gain']*(p['tip']-Z[:,2].max())
    if log: print('pressure',round(p0,3),'volume',round(vol(Y)),'last move',mv.round(3),'tip',Z[Z[:,2].argmax()].round(2))
    R=X.copy(); R[f]=Y[:nf]; R[m[f]]=Y[:nf]*[-1,1,1]; mid=np.abs(X[:,0])<=.05; w=np.zeros(n); w[f]=1-hf; w[m[f]]=1-hf; return R,w,s
def settle(X,Q,m,Y,w,s,up=2.3,low=.42):
    """the volume runs out softly towards collar bone, breastbone and arm pit; only the lower half keeps its fold"""
    F=tris(Y,Q); i=np.where((X[:,0]>0)&(w>.5))[0]; t=Y[i[Y[i,2].argmax()]]; y=Y[:,1]; hi=st(t[1]-1.5,t[1]+5.,y); sd=np.minimum(s,s[m]); near=np.exp(-(np.maximum(sd-1.2,0)/2.2)**2)*np.exp(-(np.minimum(sd+.6,0)/2.4)**2); k=(sd<8)&(y>100)&(y<130); ell=np.where(k,low+(up-low)*hi*near,0.); Z=fair(Y,F,ell); return .5*(Z+Z[m]*[-1,1,1])
def bust(X,Q,m,wa,p=PA,log=True):
    q=dict(p); Y,w,s=hang2(X,Q,m,wa,q,log); Z=settle(X,Q,m,Y,w,s); return Z,w,s
def section(X,Q,x0):
    """side view of the surface at the plane x=x0: (y,z) of the front"""
    F=tris(X,Q); s=X[:,0]-x0; P=[]
    for a,b in ((0,1),(1,2),(2,0)): i,j=F[:,a],F[:,b]; k=(s[i]*s[j]<0); t=s[i[k]]/(s[i[k]]-s[j[k]]); P.append(X[i[k]]+(X[j[k]]-X[i[k]])*t[:,None])
    P=np.concatenate(P); return P[(P[:,2]>0)&(P[:,1]>100)&(P[:,1]<130)][:,1:]
if __name__=='__main__':
    D=pickle.load(open('fig2.pkl','rb')); from fig3 import collar_base,pelvis
    X=collar_base(D['A'],D['Q'],D['L'],D['m']); X=pelvis(X,D['Q'],D['L'],D['m']); import time; t=time.time(); Y,w,s=hang2(X,D['Q'],D['m'],D['wa']); print('seconds',round(time.time()-t,1)); i=np.where(X[:,0]>0)[0]; j=i[Y[i,2].argmax()]; sec=section(Y,D['Q'],Y[j,0]); o=np.argsort(sec[:,0]); yy=np.arange(104,128,1.); print('front line at the foremost point:',[(float(y),round(float(sec[abs(sec[:,0]-y)<.7][:,1].max()),1)) for y in yy if (abs(sec[:,0]-y)<.7).any()]); pickle.dump(dict(X=Y,w=w,wall=X),open('b2.tmp.pkl','wb'))
