"""joins the new face to scalp, ear and neck and evens it out: every quad is drawn to the nearest rectangle while the points stay on the surface of the head"""
from facetopo import *
from wirelook import wire
import cv2,time
S_='../out/r9/'
class Joined:
    def __init__(s,O,L):
        G=O.G; n=O.n; ms=G['m']; drop=np.zeros(len(O.Q),bool); key={tuple(sorted(q)):i for i,q in enumerate(O.Q)}
        for f in O.inside: drop[key[tuple(sorted(O.QH[f]))]]=True
        kept=O.Q[~drop]; s.nk=len(kept); lp=np.full(len(L.P),-1); P=[]; mir={}; c=n
        for i,t in enumerate(L.tag):
            if t in L.old: lp[i]=L.old[t]; continue
            lp[i]=c; P.append(L.P[i]); c+=1
        rp=np.full(len(L.P),-1)
        for i,t in enumerate(L.tag):
            if t in L.old: rp[i]=ms[L.old[t]]; continue
            if abs(L.P[i][0])<1e-9: rp[i]=lp[i]; continue
            rp[i]=c; P.append(L.P[i]*[-1,1,1]); c+=1
        X=np.r_[O.lim,np.array(P)]; Q=np.r_[kept,lp[L.Q],rp[L.Q][:,::-1]]; m=np.r_[ms,np.zeros(c-n,int)]; m[lp]=rp; m[rp]=lp; u=np.unique(Q); ix=np.full(c,-1); ix[u]=np.arange(len(u))
        s.X=X[u]; s.Q=ix[Q]; s.m=ix[m[u]]; s.src=np.where(u<n,u,-1); s.lp=ix[lp]; s.rp=ix[rp]; s.tag=L.tag; s.newf=np.zeros(len(Q),bool); s.newf[s.nk:]=True; assert (s.m>=0).all() and (s.m[s.m]==np.arange(len(u))).all(); hd=np.r_[G['hd'],np.ones(c-n,bool)][u]; s.hd=hd; ear=np.zeros(c); ear[O.mp]=O.H.ear; s.ear=ear[u]; mp=np.zeros(c,bool); mp[O.mp]=True; mp[n:]=True; s.head=np.where(mp[u])[0]; s.L=L; s.O=O
        g=lambda A:ix[lp[A]]; s.g={k:g(getattr(L,'g'+k)) for k in 'EMNCFBJPUW'}
def rect(P,Q,k,tb=None):
    """corners of the rectangle nearest to every quad; k: how much it is drawn towards a square; tb: wanted distance across the rings (0 = free)"""
    p=P[Q]; c=p.mean(1); a=.5*(p[:,1]-p[:,0]+p[:,2]-p[:,3]); b=.5*(p[:,3]-p[:,0]+p[:,2]-p[:,1]); la=np.linalg.norm(a,axis=1,keepdims=True); lb=np.linalg.norm(b,axis=1,keepdims=True); u,v=a/np.maximum(la,1e-9),b/np.maximum(lb,1e-9); q=unit(u+v); r=unit(u-v); u2,v2=(q+r)/np.sqrt(2),(q-r)/np.sqrt(2); l1=np.maximum((a*u2).sum(1,keepdims=True),1e-4); l2=np.maximum((b*v2).sum(1,keepdims=True),1e-4); g=np.sqrt(l1*l2); l1,l2=l1**(1-k)*g**k,l2**(1-k)*g**k; l2=l2 if tb is None else np.where(tb[:,None]>0,.35*l2+.65*tb[:,None],l2); a,b=u2*l1/2,v2*l2/2
    return np.stack([c-a-b,c+a-b,c+a+b,c-a+b],1),1/np.maximum(l1*l2,1e-4)[:,0]
def vn(X,Q):
    p=X[Q]; n=np.cross(p[:,2]-p[:,0],p[:,3]-p[:,1]); N=np.zeros_like(X)
    for k in range(4): np.add.at(N,Q[:,k],n)
    return unit(N)
def even(J,it=160,k=.12,pinmid=True,rings=7,om=.9,log=False):
    X=J.X.copy(); n=len(X); Q=J.Q; new=np.where(J.src<0)[0]; seam=np.r_[J.lp[[i for i,t in enumerate(J.tag) if t in J.L.old]],J.rp[[i for i,t in enumerate(J.tag) if t in J.L.old]]]; fr=np.zeros(n,bool); fr[new]=True; fr[seam]=True
    for _ in range(rings): f=fr[Q].any(1); fr[Q[f]]=True
    fr&=(J.ear<.01); bd=np.unique(np.r_[J.g['E'][0],J.g['M'][-1]]); bd=np.r_[bd,J.m[bd]]; fr[bd]=False; mid=np.where(abs(X[:,0])<1e-9)[0]
    fr&=X[:,1]>(131.6-.0*X[:,2]); fr&=X[:,2]>-4.5; hold=J.g['W'][-1]; fr[hold]=False; fr[J.m[hold]]=False; low=np.unique(np.r_[J.g['P'].ravel(),J.g['U'].ravel(),J.g['W'].ravel(),J.g['J'][5:].ravel()]); isl=np.zeros(n,bool); isl[low]=True; isl[J.m[low]]=True
    e=np.unique(np.sort(np.concatenate([Q[:,[a,(a+1)%4]] for a in range(4)]),1),axis=0); import scipy.sparse as sp; A=sp.csr_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)); A=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A; soft=isl.astype(float)
    for _ in range(2): soft=np.maximum(isl,A@soft)
    soft=np.where(isl,1,.0)
    for _ in range(3): soft=np.where(isl&(A@soft>.999),1,A@soft)
    if pinmid: g=J.g; fr[g['C'][1:,-1]]=False; fr[g['B'][:2,-1]]=False      # the rows of the nose stay at their heights
    tb=np.zeros(len(Q)); nE=J.g['E'].shape; nM=J.g['M'].shape
    E_=np.tile(np.repeat([.17,.22,.29,.37],nE[1]),2); o=0; per=len(J.Q)-J.nk; h=per//2; cnt=lambda k:(J.g[k].shape[0]-1)*(J.g[k].shape[1]-(k!='E')); a0=J.nk; tb[a0:a0+cnt('E')]=np.repeat([.17,.22,.29,.37],nE[1]); tb[a0+h:a0+h+cnt('E')]=np.repeat([.17,.22,.29,.37],nE[1]); mt=np.repeat([.36,.33,.29,.25,.21,.17,.12],nM[1]-1)
    for z in (a0,a0+h): tb[z+cnt('E'):z+cnt('E')+cnt('M')]=mt
    use=fr[Q].any(1); q=Q[use]; fi=np.where(fr)[0]; F=q.ravel(); t0=time.time()
    for i in range(it):
        R,w=rect(X,q,k,tb[use]); a=np.zeros((n,3)); b=np.zeros(n); W=np.repeat(w,4); np.add.at(a,F,R.reshape(-1,3)*W[:,None]); np.add.at(b,F,W); Y=X.copy(); t=a[fi]/b[fi,None]; t+=soft[fi,None]*((A@X)[fi]-t); Y[fi]+=om*(t-X[fi]); Y=.5*(Y+Y[J.m]*[-1,1,1]); Y[mid,0]=0; l=fi[X[fi,0]>=-1e-9]; Nv=vn(Y,Q); la,lb=l[~isl[l]],l[isl[l]]; Y[la]=J.O.on(Y[la]); Y[lb]=J.O.onn(Y[lb],Nv[lb]); Y[mid,0]=0; r=l; Y[J.m[r]]=Y[r]*[-1,1,1]; d=np.linalg.norm(Y-X,axis=1).max(); X=Y
        if log and i%40==0: print(i,round(d,4),round(time.time()-t0,1),'s')
    return X
def quality(X,Q):
    p=X[Q]; e=np.roll(p,-1,1)-p; l=np.linalg.norm(e,axis=2); u=e/np.maximum(l,1e-9)[...,None]; an=np.degrees(np.arccos(np.clip(-(u*np.roll(u,1,1)).sum(2),-1,1))); return an.min(1),an.max(1),np.maximum(l[:,0]+l[:,2],l[:,1]+l[:,3])/np.maximum(np.minimum(l[:,0]+l[:,2],l[:,1]+l[:,3]),1e-9),l
def show(X,Q,name,c=(3,144,0),span=27,vs=((0,0),(45,0),(90,0),(40,-40)),sel=None): cv2.imwrite(S_+name,np.hstack([wire(X,Q if sel is None else Q[sel],a,e,c=c,span=span,size=(860,900)) for a,e in vs]))
if __name__=='__main__':
    O=Old(); L=Layout(O); J=Joined(O,L); print('joined',len(J.X),len(J.Q)); X=even(J,it=int(sys.argv[1]) if len(sys.argv)>1 else 160,k=float(sys.argv[2]) if len(sys.argv)>2 else .12,log=True); J.X=X; a,b,r,l=quality(X,J.Q[J.newf]); print('angles',np.percentile(a,[0,1,5,50]).round(0),np.percentile(b,[50,95,99,100]).round(0),'aspect',np.percentile(r,[50,95,100]).round(1),'edge',np.percentile(l,[0,5,50,95,100]).round(2)); hd=J.hd[J.Q].all(1); show(X,J.Q[hd],'ft1.png'); L.O=None; pickle.dump(dict(X=X,Q=J.Q,m=J.m,src=J.src,hd=J.hd,head=J.head,ear=J.ear,g=J.g,newf=J.newf),open('ft1.pkl','wb'))
