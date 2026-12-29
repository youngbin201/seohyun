"""puts the regular face into the skin: figure in the old mesh (fig5 -> skin3o.pkl, rig2o.pkl) + new face and neck (ft1/ft2.pkl) -> skin3.pkl, rig2.pkl and h3.pkl (what the face rig needs).
The cage is solved so that the drawn points lie exactly where they were shaped. Around the collar bones every quad is cut once into four, so nothing has to be cut irregularly later"""
from facejoin import *; import scipy.sparse as sp, scipy.sparse.linalg as sla
from types import SimpleNamespace as NS_
def limit_op(n,Q,up=2):
    M=None; q=Q; m=n
    for _ in range(up): A,q=cc(m,q); m=A.shape[0]; M=A if M is None else A@M
    return M.tocsr()[:n]
def bary(mesh,P,sel=None):
    """matrix: values at the points of a triangle mesh -> values at the places P"""
    F=mesh.faces if sel is None else mesh.faces[sel]; g=trimesh.Trimesh(mesh.vertices,F,process=False); p,_,t=trimesh.proximity.closest_point(g,P); f=np.asarray(g.faces)[t]; b=trimesh.triangles.points_to_barycentric(np.asarray(g.vertices)[f],p); b=np.clip(b,0,1); b/=b.sum(1,keepdims=True); return sp.csr_matrix((b.ravel(),(np.repeat(np.arange(len(P)),3),f.ravel())),shape=(len(P),len(mesh.vertices)))
def split(X,Q,fields,R):
    """cuts the quads R once into four; neighbours become triangles where one of their edges got a middle point"""
    n=len(X); Q=np.asarray(Q); e=np.sort(np.stack([Q,np.roll(Q,-1,1)],-1).reshape(-1,2),1); ue,inv=np.unique(e,axis=0,return_inverse=True); inv=inv.reshape(-1,4)
    while True:
        cut=np.zeros(len(ue),bool); cut[inv[R]]=True; c=cut[inv].sum(1); more=(~R)&(c>=3)
        if not more.any(): break
        R=R|more
    A,q2=cc(n,Q); ne=len(ue); B=(A@X); key={tuple(a):i for i,a in enumerate(ue)}
    # order of the middle points in cc: unique sorted edges, the same as here
    en=np.full(ne,-1); en[cut]=n+np.arange(cut.sum()); fn=np.full(len(Q),-1); fn[R]=n+cut.sum()+np.arange(R.sum()); inner=np.ones(n,bool); inner[Q[~R]]=False; inner&=np.isin(np.arange(n),Q[R])
    pick=np.r_[np.where(cut)[0]+n,np.where(R)[0]+n+ne]; Xn=np.r_[X,B[pick]]; Xn[:n][inner]=B[:n][inner]; out={}
    for k,v in fields.items(): w=np.asarray(A@v.astype(float)); w=w[pick]; out[k]=np.concatenate([v,(w>.5) if v.dtype==bool else w])
    O=[]
    r=np.where(R)[0]
    for k in range(4): O.append(np.stack([Q[r,k],en[inv[r,k]],fn[r],en[inv[r,k-1]]],1))
    keep=(~R)&(c==0); O.append(Q[keep]); ex=[]
    for f in np.where((~R)&(c>0))[0]:
        q=Q[f]; m=[en[inv[f,k]] for k in range(4)]; s=[k for k in range(4) if m[k]>=0]
        if len(s)==1: k=s[0]; a,b,c_,d=[q[(k+i)%4] for i in range(4)]; M=m[k]; ex+=[[a,M,d,d],[M,c_,d,d],[M,b,c_,c_]]
        elif (s[1]-s[0])==2: k=s[0]; a,b,c_,d=[q[(k+i)%4] for i in range(4)]; M,K=m[k],m[(k+2)%4]; ex+=[[a,M,K,d],[M,b,c_,K]]
        else: k=s[0] if s[1]-s[0]==1 else s[1]; a,b,c_,d=[q[(k+i)%4] for i in range(4)]; M,K=m[k],m[(k+1)%4]; ex+=[[M,b,K,K],[a,M,d,d],[M,K,d,d],[K,c_,d,d]]
    O.append(np.array(ex).reshape(-1,4)); return Xn,np.concatenate(O),out,(int(R.sum()),len(ex))
def convert(f1='ft1.pkl',f2='ft2.pkl',log=True):
    G=pickle.load(open('skin3o.pkl','rb')); rg=pickle.load(open('rig2o.pkl','rb')); O=Old(); J=pickle.load(open(f1,'rb')); K=pickle.load(open(f2,'rb')); src,Q,m,new=J['src'],J['Q'],J['m'],J['src']<0; n=len(src); ol=~new
    # ---- positions
    far=np.linalg.norm(limit_op(len(G['X']),G['Q'])@G['X']-O.lim,axis=1); X=np.zeros((n,3)); X[ol]=G['X'][src[ol]]; X[new]=K['X'][new]; ring=new.copy(); ring[np.unique(Q[new[Q].any(1)])]=True; moved=np.zeros(n,bool); moved[ol]=np.linalg.norm(K['X'][ol]-O.lim[src[ol]],axis=1)>1e-7; S=np.where(ring|moved)[0]; print('largest shift of the figure where the new neck joins it',far[src[S[~new[S]]]].max().round(4),'cm'); L=limit_op(n,Q); T=K['X'].copy(); so=S[~new[S]]; T[so]+=(limit_op(len(G['X']),G['Q'])@G['X']-O.lim)[src[so]]
    c=np.ones(n,bool); c[S]=False; c=np.where(c)[0]; A=L[S][:,S].tocsc(); X[S]=sla.splu(A).solve(T[S]-L[S][:,c]@X[c]); X=.5*(X+X[m]*[-1,1,1]); print('drawn points off their place by at most',np.linalg.norm((L@X)[S]-T[S],axis=1).max().round(5),'cage moved from them by up to',np.linalg.norm(X[S]-T[S],axis=1).max().round(3))
    import earmove; Xo=X; X=earmove.moved(X,Q,m,J['ear'])
    # ---- weights, shapes of the mouth
    u=np.unique(O.q3[((O.V[:,1]>127.5)&(np.hypot(O.V[:,0],O.V[:,2])<13))[O.q3].all(1)]); op=O.op[u]; P=J['X'][new]; W=np.zeros((n,rg['W'].shape[1])); W[ol]=rg['W'][src[ol]]; B=bary(O.mesh,P); w=np.maximum(B@(op@rg['W']),0); W[new]=w/w.sum(1,keepdims=True)
    H=O.H; ix=np.where(np.isin(np.arange(n),J['head']))[0]; hv=np.full(n,-1); hv[ix]=np.arange(len(ix)); g=J['g']; cen=O.SV[O.SF].mean(1); ml=O.lim[np.r_[O.mu,O.ml[::-1]]]; o=np.argsort(ml[:,0]); yl=np.interp(cen[:,0],ml[o,0],ml[o,1]); mo=(abs(cen[:,0])<1.62)&(abs(cen[:,1]-yl)<1.3)&(cen[:,2]>4); up,dn=np.where(~(mo&(cen[:,1]<yl)))[0],np.where(~(mo&(cen[:,1]>yl)))[0]
    M=g['M']; h=(M.shape[1]-1)//2; iu=np.unique(np.r_[M[:,:h+1].ravel(),J['m'][M[:,:h+1]].ravel()]); il=np.setdiff1d(np.unique(np.r_[M[:,h+1:].ravel(),J['m'][M[:,h+1:]].ravel()]),iu); Bh=sp.lil_matrix((n,len(u))); rest=np.setdiff1d(np.where(new)[0],np.r_[iu,il]); iu,il=[a[new[a]] for a in (iu,il)]
    parts=[(rest,bary(O.mesh,J['X'][rest])),(iu,bary(O.mesh,J['X'][iu],up)),(il,bary(O.mesh,J['X'][il],dn))]; Ts=[]
    for t in H.T:
        d=np.zeros((len(G['X']),3)); d[O.mp]=H.M1@t; D=np.zeros((n,3)); D[ol]=d[src[ol]]; e=op@d
        for i,b in parts: D[i]=b@e
        Ts.append(D[ix])
    # ---- finer quads round the collar bones
    x,y,z=X.T; q=X[Q]; k=(q[...,1]>124.3).any(1)&(q[...,1].max(1)<134.0)&(abs(q[...,0]).min(1)<12.2)&(q[...,2].mean(1)>-3.6)&(q[...,1].mean(1)>124.6); k&=~np.isin(Q,np.where(new)[0]).any(1); hd=J['hd']
    fl=dict(W=W,hd=hd,ear=J['ear'],em=X-Xo); X2,Q2,fl,cnt=split(X,Q,fl,k); print('collar region: quads cut',cnt[0],'joining faces',cnt[1]); W2=fl['W']; W2/=W2.sum(1,keepdims=True); hd2=fl['hd'].astype(bool); hd2[n:]&=False; hd2[:n]=hd; d,m2=cKDTree(X2).query(X2*[-1,1,1]); assert d.max()<.02,d.max(); m2[:n]=m
    # head part of the skin
    qh=Q[(hv[Q]>=0).all(1)]; q1=hv[qh]; mh=hv[m[ix]]; assert (mh>=0).all(); lid=g['E'][0]; eL=hv[lid]; Mo=hv[np.r_[M[-1],J['m'][M[-1]][::-1][1:-1]]]; from facetopo import EU
    inn,out=O.lim[O.up[0]],O.lim[O.up[-1]]; r=J['X'][lid]; a,b=np.linalg.norm(r-inn,axis=1).argmin(),np.linalg.norm(r-out,axis=1).argmin(); l=np.roll(eL,-a); b=(b-a)%len(l); s1,s2=l[:b+1],np.r_[l[b:],l[0]][::-1]; Y=X[ix]; s1,s2=(s1,s2) if Y[s1,1].mean()>Y[s2,1].mean() else (s2,s1); print('lid points above, below',len(s1),len(s2),'corners',Y[s1[[0,-1]]].round(2).tolist())
    H3=NS_(X1=Y,Q1=q1,F1=tris(Y,q1),m1=mh,M1=sp.identity(len(ix),format='csr'),T=Ts,tn=H.tn,mouth1=Mo,eyeL1=eL,eyeR1=mh[eL],lids=(s1,s2),ear=J['ear'][ix],n1=len(ix)); pickle.dump(dict(H=H3),open('h3.pkl','wb'))
    G2=dict(X=X2,Q=Q2,F=tris(X2,Q2),mp=ix,hd=hd2,m=m2,ear=fl['ear'],em=fl['em'],figure=G.get('figure'),newface=True); pickle.dump(G2,open('skin3.pkl','wb')); pickle.dump(dict(rg,W=W2),open('rig2.pkl','wb')); print('skin',len(X2),'points',len(Q2),'faces, head',len(ix),'points'); return G2,H3
if __name__=='__main__': convert()
