"""shorts, panty and bra as they are exported: body panels (front/back chart) and trims laid out on one shared sheet"""
from tools import *; import pickle; from uvtool import *; from mesh2 import tris,normals; from lower import legang,bloops
import scipy.sparse as sp; from scipy.sparse.linalg import spsolve
SPLIT=dict(shorts=-.35,panty=-.35,bra=-.2); STRIPS={}      # name -> (row in the sheet, height px)
def tutte(V,T):
    """flat start without folds: border on a circle, inside averaged"""
    L=max(bloops(T),key=len); n=len(V); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(V[np.r_[L,L[:1]]],axis=0),axis=1))]; a=2*np.pi*l[:-1]/l[-1]; e=np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1),axis=0); A=sp.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); D=sp.diags(np.asarray(A.sum(1)).ravel()); M=(D-A).tocsr(); fr=np.setdiff1d(np.arange(n),L); uv=np.zeros((n,2)); uv[L]=np.stack([np.cos(a),np.sin(a)],1)
    for k in (0,1): uv[fr,k]=spsolve(M[fr][:,fr].tocsc(),-(M[fr][:,L]@uv[L,k]))
    ar=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1).sum()/2; return uv*np.sqrt(ar/np.pi)
def tailor(g):
    """shorts: the legs stay apart below the crotch as in the drawing"""
    from sculpt import st; V0,F=g['V'],g['F']; open_=lambda X,s,w:X[:,0]+(s*(.40+np.abs(X[:,0])*(1-.40/2.6))-X[:,0])*w*(np.abs(X[:,0])<2.6)
    V=V0.copy(); V[:,0]=open_(V0,np.where(V0[:,0]<0,-1,1),st(78.9,77.9,V0[:,1])); N=g['N']+normals(V,F)-normals(V0,F); g=dict(g,V=V,N=N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)); t2=[]
    for t in g['trims']:
        X=t['V'].copy(); m=t['V'][:,0].mean(); f=tris(t['V'],t['Q']); X=X+normals(t['V'],f)*(.03+.05*st(1.,-1.,X[:,2:3])+.08*st(5.,2.,np.abs(X[:,:1]))*(X[:,2:3]>0) if X[:,1].mean()<92 else 0)
        if abs(m)>2: X[:,0]=open_(X,np.sign(m),st(80.,78.6,X[:,1]))
        t2.append(dict(t,V=X))
    g['trims']=t2; return g
def gusset(V,W,uv):
    """saddle between the two legs of the shorts: closes the gap above the bindings with a smooth arch. V, W, uv: the panels it is sewn to"""
    from scipy.spatial import cKDTree; from scipy.interpolate import CubicSpline; c=np.array([[79.9,1.15],[79.2,1.1],[78.6,.95],[78.2,.65],[77.95,.05],[77.9,-1.],[78.0,-2.6],[78.5,-3.9],[79.2,-4.4]]); l=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]; C=CubicSpline(l,c)(np.linspace(0,l[-1],15)); xs=np.array([-1.3,-.85,-.5,-.34,-.17,0,.17,.34,.5,.85,1.3]); q=np.linspace(0,1,15); fade=np.interp(q,[0,.12,.3,.8,1],[.1,.35,1,1,.2]); m,k=len(C),len(xs)
    P=np.stack([np.stack([xs,C[a,0]-.62*fade[a]*(np.minimum(np.abs(xs),.5)/.4)**2.2,np.full(k,C[a,1])],1) for a in range(m)]).reshape(-1,3); G=np.arange(m*k).reshape(m,k); T=tris(P,np.stack([G[:-1,:-1],G[1:,:-1],G[1:,1:],G[:-1,1:]],-1).reshape(-1,4)); N=normals(P,T)
    if N[G[7,5],1]>0: T=T[:,::-1]; N=-N
    # each edge moves with the leg it is sewn to, the middle half with one and half with the other
    def side(sg): k_=np.where((V[:,0]*sg>.15)&(np.abs(V[:,0])<2.5)&(V[:,1]<81))[0]; d,i=cKDTree(V[k_]).query(np.c_[np.full(m,sg*.5),C],k=6); w=1/(d+.2)**2; w/=w.sum(1,keepdims=True); W_=(W[k_[i]]*w[...,None]).sum(1); return np.stack([np.convolve(np.pad(W_[:,j],2,mode='edge'),[.1,.2,.4,.2,.1],'valid') for j in range(W_.shape[1])],1)
    t=np.clip((xs+.5),0,1); t=t*t*(3-2*t); We=(side(1)[:,None]*t[None,:,None]+side(-1)[:,None]*(1-t)[None,:,None]).reshape(m*k,-1); top=np.interp(C[:,0],[78.7,79.3],[1,0]).repeat(k)[:,None]*(P[:,2:3]>0)+(P[:,2:3]<=0); from rig2 import BONES; H=np.zeros_like(We); H[:,BONES.index('hips')]=1; We=We*top+H*(1-top); a=np.argmin(np.linalg.norm(V-[.6,80.3,5.2],axis=1)); return dict(V=P,N=N,T=T,W=We/We.sum(1,keepdims=True),uv=uv[a]+np.stack([P[:,0],-P[:,2]],1)*.0002)
def own_leg(W,x):
    """cloth of one leg never follows the other: x is the side (+1 / -1) every point belongs to"""
    from rig2 import BONES
    W=W.copy(); 
    for i,b in enumerate(BONES):
        if b.startswith(('thigh','calf','foot','toes')) and b[-1]=='L': j=BONES.index(b[:-1]+'R'); l,r=x>0,x<0; W[l,i]+=W[l,j]; W[l,j]=0; W[r,j]+=W[r,i]; W[r,i]=0
    return W
def panels():
    C=[]; K=pickle.load(open('clothw.pkl','rb')); out={}
    for name in ('shorts','panty','bra'):
        g=pickle.load(open(name+'.pkl','rb')); g=tailor(g) if name=='shorts' else g; w=K[name]; V,F,N=g['V'],g['F'],g['N']; zc=V[F][:,:,2].mean(1); front=zc>SPLIT[name]; out[name]=dict(g=g,w=w,ch=[])
        import scipy.sparse.csgraph as cg
        for side,sel in (('front',front),('back',~front)):
            # little islands go to the other side
            f=np.where(sel)[0]; T=F[f]; n=len(V); A=sp.coo_matrix((np.ones(3*len(T)),(T.ravel(),np.roll(T,-1,1).ravel())),shape=(n,n)); _,l=cg.connected_components(A,directed=False); c=np.bincount(l[T[:,0]]); big=c.argmax()
            if name!='bra' and (l[T[:,0]]!=big).any(): print(name,side,'islands',np.sort(c[c>0])[::-1][:5])
            for q in np.where(c>0)[0]:
                ff=f[l[T[:,0]]==q]; u,inv=np.unique(F[ff],return_inverse=True); t=inv.reshape(-1,3)
                if len(ff)<20: continue          # slivers left by the cut
                uv0=tutte(V[u],t); uv=arap(V[u],t,uv0,120); s,fl=quality(V[u],t,uv); uv=upright(uv,V[u]); print(name,side,len(ff),'stretch',np.percentile(s,[1,50,99]).round(2),'flipped',fl,'size',np.ptp(uv,axis=0).round(1)); d=dict(name=name,side=side,v=u,ids=t,uv=uv); C.append(d); out[name]['ch'].append(d)
    return C,out
def strips(out):
    """trims: closed grids get a double seam column. returns list of dict(name, V, N, W, T, s (cm along), r (row 0..1))"""
    L=[]
    for name,o in out.items():
        g,w=o['g'],o['w']; items=[(t,tw,'trim%d'%i,True) for i,(t,tw) in enumerate(zip(g['trims'],w['trims']))]+[(t,tw,'strap%d'%i,False) for i,(t,tw) in enumerate(zip(g.get('straps',[]),w.get('straps',[])))]
        for t,tw,nm,cl in items:
            m,k=t['m'],t['k']; P=t['V'].reshape(m,k,3); f=tris(t['V'],t['Q']); N=normals(t['V'],f).reshape(m,k,3); W=tw.reshape(m,k,-1); sm=t['smooth'].reshape(m,k,3)
            if cl: P,N,W,sm=[np.concatenate([a,a[:1]]) for a in (P,N,W,sm)]; m+=1
            c=P.mean(1); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; G=np.arange(m*k).reshape(m,k); Q=np.stack([G[:-1,:-1],G[1:,:-1],G[1:,1:],G[:-1,1:]],-1).reshape(-1,4); V=P.reshape(-1,3); T=tris(V,Q); nn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
            if (nn*N.reshape(-1,3)[T].mean(1)).sum()<0: T=T[:,::-1]
            L.append(dict(name=name,part=nm,V=V,N=N.reshape(-1,3),W=W.reshape(m*k,-1),T=T,s=np.repeat(s,k),r=np.tile(np.linspace(0,1,k),m),smooth=sm.reshape(-1,3),len=s[-1],k=k,m=m))
    return L
SH=1024
def build():
    C,out=panels(); L=strips(out); w0=80.
    lens={}; rows=[]
    for q in L: key=(q['name'],'leg' if (q['name'] in('shorts','panty') and q['V'][:,1].mean()<90) else ('strap' if 'strap' in q['part'] else ('waist' if q['name']!='bra' else ('top' if q['V'][:,1].mean()>111.5 else 'band')))); q['key']=key; lens[key]=max(lens.get(key,0),q['len'])
    hs={('shorts','leg'):22,('shorts','waist'):46,('panty','leg'):20,('panty','waist'):22,('bra','top'):20,('bra','band'):30,('bra','strap'):22}; y=6; pos={}
    for k in hs: pos[k]=(y,hs[k]); y+=hs[k]+10
    top=y
    for W in np.arange(60,130,1.5):   # widest scale that still fits under the strips
        P,h=bitpack([(c['uv'],c['ids'],(0,1,2,3)) for c in C],W,.9)
        if h/W*SH<=SH-top-4: break
    px=SH/W; print('sheet',round(px,1),'px/cm, height used',round(h*px),'of',SH-top); M={}
    for c,p in zip(C,P): c['sheet']=np.stack([p[:,0]*px,top+p[:,1]*px],1)/SH
    for name,o in out.items():
        g,w=o['g'],o['w']; V=[];N=[];uv=[];Wt=[];T=[];kind=[];aux=[];off=0
        for c in o['ch']: V.append(g['V'][c['v']]); N.append(g['N'][c['v']]); uv.append(c['sheet']); X_=g['V'][c['v']]; Wt.append(own_leg(w['W'][c['v']],np.where((np.abs(X_[:,0])>.3)&(X_[:,1]<79.),np.sign(X_[:,0]),0))); T.append(c['ids']+off); kind.append(np.full(len(c['v']),0 if c['side']=='front' else 1)); aux.append(np.c_[g['f'][c['v']],np.zeros(len(c['v']))]); off+=len(c['v'])
        for q in L:
            if q['name']!=name: continue
            if q['key'][1]=='leg': q['W']=own_leg(q['W'],np.full(len(q['V']),np.sign(q['V'][:,0].mean())))
            yy,hh=pos[q['key']]; u=(8+q['s']/lens[q['key']]*(SH-16))/SH; v=(yy+1+q['r']*(hh-2))/SH; V.append(q['V']); N.append(q['N']); uv.append(np.stack([u,v],1)); Wt.append(q['W']); T.append(q['T']+off); kind.append(np.full(len(u),2 if q['key'][1]=='leg' else (4 if q['key'][1]=='strap' else 3))); aux.append(np.c_[q['s'],q['r']]); off+=len(u)
        nt=sum(len(t) for t in T)
        if name=='shorts': h=gusset(np.concatenate(V),np.concatenate(Wt),np.concatenate(uv)); V.append(h['V']); N.append(h['N']); uv.append(h['uv']); Wt.append(h['W']); T.append(h['T']+off); kind.append(np.full(len(h['V']),1)); aux.append(np.zeros((len(h['V']),2)))
        V=np.concatenate(V); T=np.concatenate(T); N=np.concatenate(N); uv=np.concatenate(uv); a=uv[T]; d=(a[:,1]-a[:,0]); e=(a[:,2]-a[:,0]); M[name]=dict(name=name,V=V,N=N,uv=uv,W=np.concatenate(Wt),T=T,kind=np.concatenate(kind),aux=np.concatenate(aux),painted=nt,patch=len(h['V']) if name=='shorts' else 0); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); print(name,len(V),'verts',len(T),'tris, against normals',((fn*N[T].mean(1)).sum(1)<0).sum(),'mirrored uv',((d[:,0]*e[:,1]-d[:,1]*e[:,0])<0).sum())
    M['px']=px; M['pos']=pos; M['lens']=lens; return M
if __name__=='__main__':
    m=build(); pickle.dump(m,open('innermesh.pkl','wb')); im=np.full((1024,1024,3),255,np.uint8)
    for n,c in (('shorts',(60,60,60)),('panty',(200,120,60)),('bra',(60,120,200))):
        for t in m[n]['T']: cv2.polylines(im,[np.round(m[n]['uv'][t]*[1024,1024]*[1,-1]*8+[0,1024*8]).astype(np.int32)],True,c,1,cv2.LINE_AA,3)
    cv2.imwrite(S+'uvi.png',im)
