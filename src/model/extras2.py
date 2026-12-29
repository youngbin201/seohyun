"""per-point extras of the render meshes: soft ambient occlusion for every outfit state, skin that is hidden under cloth, calm shading normals for the face"""
import pickle,time,numpy as np
from scipy.spatial import cKDTree
import ao,earmove
unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def weld(V,T,q=1e-3):
    """same place = same point"""
    _,i,inv=np.unique(np.round(V/q).astype(np.int64),axis=0,return_index=True,return_inverse=True); return i,inv.ravel()
def smooth(V,T,a,it): i,inv=weld(V,T); b=np.zeros((len(i),)+a.shape[1:]); c=np.bincount(inv,minlength=len(i)); np.add.at(b,inv,a); b/=c.reshape((-1,)+(1,)*(a.ndim-1)); return ao.smooth(V[i],inv[T],b,it=it)[inv]
def load():
    H=pickle.load(open('headmesh2.pkl','rb')); from skinmesh import build; o,_=build(); g=pickle.load(open('hoodmesh.pkl','rb')); g=dict(g,name='hoodie',T=g['F']); I=pickle.load(open('innermesh.pkl','rb')); h=pickle.load(open('hairmesh.pkl','rb')); M=dict(face=H['face'],body=o['body'],lines=H['lines'],eyes=H['eyes'],mouth=H['mouth'],hoodie=g,shorts=I['shorts'],panty=I['panty'],bra=I['bra'],hair=h); return M
def under(V,T,Ns):
    """0..1 how much a point belongs to the underside of the jaw and the neck. Follows the new face grid: the loops along the jaw and the neck behind them, and in front of them the edge where the form turns down"""
    import trimesh; K=pickle.load(open('ft2.pkl','rb')); X,Q,m,g=K['X'],K['Q'],K['m'],K['g']; f=np.full(len(X),-1.); y,z=X[:,1],X[:,2]; f[K['src']<0]=0.
    P=np.asarray(g['P'])
    up_=st(141.0,139.4,y)      # the loops climb in front of the ear; there they are cheek, not underside
    for i,w in ((0,.55),(1,.85),(2,1.)): f[P[i]]=w*up_[P[i]]
    for k in ('U','W'): q=np.asarray(g[k]).ravel(); f[q]=st(141.9,140.3,y[q])
    f[m]=np.maximum(f,f[m]); old=K['src']>=0; f[old]=st(.9,-.9,y-np.interp(-z,[-1.,1.5,4.,9.],[141.,140.4,139.6,138.6]))[old]; f=np.clip(f,0,1); F=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]); F=F[(X[F][:,:,1]>128).all(1)]; M=trimesh.Trimesh(X,F,process=False); q,_,t=trimesh.proximity.closest_point(M,V); w=trimesh.triangles.points_to_barycentric(X[F[t]],q); w=np.clip(w,0,1); w/=w.sum(1,keepdims=True); o=(f[F[t]]*w).sum(1)
    turn=st(.70,.92,-Ns[:,1])*(V[:,1]<139.6)*(V[:,2]>-1.); return np.clip(smooth(V,T,np.maximum(o,turn),2),0,1)
def broad(V,N,T,w,s,r):
    """normals averaged over the surface nearby"""
    Q=np.zeros_like(N); t=cKDTree(V)
    for i in range(0,len(V),1200):
        for j,q in enumerate(t.query_ball_point(V[i:i+1200],r)): d=((V[q]-V[i+j])**2).sum(1); Q[i+j]=(N[q]*(w[q]*np.exp(-d/(2*s*s)))[:,None]).sum(0)
    return unit(Q)
def calm(m):
    """face normals for shading: the broad form only (sockets, nose and lips smoothed away), bent towards an egg, so that light runs over forehead, temple and cheek in one soft sweep; the neck keeps its own"""
    V,N,T=m['V'],m['N'],m['T']; x,y,z=abs(V[:,0]),V[:,1],V[:,2]; ar=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1)/6; a=np.zeros(len(V)); [np.add.at(a,T[:,k],ar) for k in range(3)]
    eye=np.hypot((x-4.2)/3.0,(y-144.4)/2.0); mo=np.hypot(x/2.6,(y-138.7)/1.4); no=np.hypot(x/1.7,(y-142.2)/2.4); ear=(x>7.)&(z<1.8+earmove.D)&(y>140)&(y<148.5); w=a*np.where(z>1,st(.8,1.25,eye)*st(.8,1.3,mo)*st(.7,1.35,no),1)*np.where(ear,.0,1.)+1e-7
    neck=under(V,T,broad(V,N,T,w,.55,1.8)); Q=broad(V,N,T,w*(1.02-neck),2.0,6.2); front=st(-3.5,3.5,z)*(1-neck); e=unit((V-[0,146.2,-1.2])/np.array([8.4,12.6,10.4])**2); q=unit(Q*(1-.60*front[:,None])+e*.60*front[:,None]); f=np.maximum(front,.75*(1-neck)); return unit(N*(1-.97*f[:,None])+q*.97*f[:,None]),neck
def hidden(m,cloth,far=30.,rays=64,edge=(4.0,7.0)):
    """0..1 how surely this skin is under the cloth, measured by rays and by the way to the nearest open spot; second value: how far it may shrink"""
    c=ao.coverage(m['V'],m['N'],cloth,n=rays,far=far); c=smooth(m['V'],m['T'],c,2); o=m['V'][c<.80]; d=cKDTree(o).query(m['V'])[0] if len(o) else np.full(len(c),99.); return c,d
def extras(M):
    t=time.time(); A=lambda *k:ao.Rays([dict(V=M[q]['V'],F=M[q]['T']) for q in k]); skin=A('face','body'); hood,shorts,hair=A('hoodie'),A('shorts'),A('hair'); one=lambda n:np.ones(n); E={}
    for k in ('face','body'):
        m=M[k]; a=ao.occl(m['V'],m['N'],[skin,hood,shorts,hair],n=96); a=smooth(m['V'],m['T'],a,2); E[k]=dict(ao=a)
    hs=ao.Rays([dict(V=M[q]['V'],F=M[q]['T']) for q in ('face','body','hoodie')]); m=M['hoodie']; a=ao.occl(m['V'],m['N'],[hs,hair],n=96,eps=.14); a=smooth(m['V'],m['T'],a,1); E['hoodie']=dict(ao=np.c_[a[:,0],one(len(a)),one(len(a)),a[:,1]])
    for k in ('shorts','panty','bra'): m=M[k]; s=A('body',k); a=ao.occl(m['V'],m['N'],[s,hood,hair],n=96); a=smooth(m['V'],m['T'],a,1); E[k]=dict(ao=np.c_[a[:,0],a[:,1],one(len(a)),a[:,2]])
    hh=A('face','hair'); m=M['hair']; a=ao.occl(m['V'],m['N'],[hh,hood],n=64,eps=.18,tau=7.); a=smooth(m['V'],m['T'],a,1); E['hair']=dict(ao=np.c_[a[:,0],a[:,1],one(len(a)),one(len(a))]); print('ao',round(time.time()-t,1),{k:v['ao'].min(0).round(2).tolist() for k,v in E.items()})
    m=M['body']; ch,dh=hidden(m,hood); cs,ds=hidden(m,shorts,far=12.); E['body']['cover']=np.stack([ch,dh,cs,ds],1); ch,dh=hidden(M['face'],hood); E['face']['cover']=np.stack([ch,dh],1); soft,neck=calm(M['face']); E['face'].update(soft=soft,neck=neck); print('all',round(time.time()-t,1)); return E
if __name__=='__main__': M=load(); E=extras(M); pickle.dump(E,open('extras2.pkl','wb'))
