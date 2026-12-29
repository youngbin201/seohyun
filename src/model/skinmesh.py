"""the skin as it is exported: face and body meshes on the smooth surface, with finer triangles only where the outline would look angular (right half mirrored)"""
from tools import *; import pickle; from mesh2 import *
from scipy.spatial import cKDTree
from relief import Collar; import earmove
def limit(X,Q,up=2):
    """vertices moved to the smooth surface, with its normals"""
    n=len(X); V=X; q=Q
    for _ in range(up): M,q=cc(len(V),q); V=M@V
    F=tris(V,q); N=normals(V,F); return V[:n],N[:n],(V,q)
class Skin:
    """all points of the once refined skin that can be exported, as a linear operator on the cage points"""
    def __init__(s,G):
        s.X,s.Q,s.m=G['X'],np.where((G['Q'][:,3]==G['Q'][:,2])[:,None]*(np.arange(4)==3),-1,G['Q']),G['m']; n=s.n=len(s.X); A,q2=cc(n,s.Q); s.n2=A.shape[0]; B,q3=cc(s.n2,q2); s.op=(B@A).tocsr(); V3=s.op@s.X; F3=tris(V3,q3); N3=normals(V3,F3); s.collar=Collar(s.X,s.Q); V3=V3+N3*s.collar.height(V3,N3)[:,None]; s.N=normals(V3,F3)[:s.n2]; s.op=s.op[:s.n2]; s.V=V3[:s.n2]
        Q=s.Q; T=Q[:,3]<0; k_=np.where(T,3,4); e=[]
        for k in range(4): ok=Q[:,k]>=0; nx=np.where(k+1<k_,k+1,0); e.append(np.stack([Q[ok,k],Q[np.arange(len(Q)),nx][ok]],1))
        s.ue=np.unique(np.sort(np.concatenate(e),1),axis=0); s.key=s.ue[:,0].astype(np.int64)*n+s.ue[:,1]; s.ne=len(s.ue); assert s.n2==n+s.ne+len(Q)
        s.mirror=cKDTree(s.V).query(s.V*[-1,1,1])[1]
    def mid(s,a,b,face):
        """index of the surface point over the middle of an edge or of a quad's diagonal"""
        k=np.minimum(a,b).astype(np.int64)*s.n+np.maximum(a,b); i=np.minimum(np.searchsorted(s.key,k),s.ne-1); ok=s.key[i]==k; return np.where(ok,s.n+i,s.n+s.ne+face)
def refine(S,v,quads,faces,uv,want):
    """triangles of one chart; edges for which want(points a, b, middle) is true get their middle point"""
    if want is None:                        # every quad stays two triangles, one after the other
        a=np.linalg.norm(S.V[v[quads[:,0]]]-S.V[v[quads[:,2]]],axis=1); b=np.linalg.norm(S.V[v[quads[:,1]]]-S.V[v[quads[:,3]]],axis=1); t3=quads[:,3]==quads[:,2]; s=((a<=b)|t3)[:,None]; T=np.stack([np.where(s,quads[:,[0,1,2]],quads[:,[0,1,3]]),np.where(s,quads[:,[0,2,3]],quads[:,[1,2,3]])],1).reshape(-1,3); T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,2]!=T[:,0])]; return np.asarray(v),np.asarray(uv),T
    a=np.linalg.norm(S.V[v[quads[:,0]]]-S.V[v[quads[:,2]]],axis=1); b=np.linalg.norm(S.V[v[quads[:,1]]]-S.V[v[quads[:,3]]],axis=1); s=(a<=b)[:,None]; T=np.concatenate([np.where(s,quads[:,[0,1,2]],quads[:,[0,1,3]]),np.where(s,quads[:,[0,2,3]],quads[:,[1,2,3]])]); fc=np.r_[faces,faces]
    e=np.stack([T,np.roll(T,-1,1)],-1); va,vb=v[e[...,0]],v[e[...,1]]; md=S.mid(va,vb,np.repeat(fc[:,None],3,1)); mk=want(S.V[va],S.V[vb],S.V[md],md); v=list(v); uv=list(uv); new={}; out=[]
    def M(t,k):
        i,j=e[t,k]; key=(min(i,j),max(i,j))
        if key not in new: new[key]=len(v); v.append(int(md[t,k])); uv.append((np.asarray(uv[i])+np.asarray(uv[j]))/2)
        return new[key]
    for t in range(len(T)):
        p=T[t]; m=mk[t]; c=m.sum()
        if c==0: out.append(p); continue
        q=[M(t,k) if m[k] else -1 for k in range(3)]
        if c==3: out+=[(p[0],q[0],q[2]),(q[0],p[1],q[1]),(q[2],q[1],p[2]),(q[0],q[1],q[2])]
        elif c==1: k=int(np.where(m)[0][0]); out+=[(p[k],q[k],p[(k+2)%3]),(q[k],p[(k+1)%3],p[(k+2)%3])]
        else: k=int(np.where(~m)[0][0]); x,y,z=p[k],p[(k+1)%3],p[(k+2)%3]; a,b=q[(k+1)%3],q[(k+2)%3]; out+=[(x,y,a),(x,a,b),(b,a,z)]
    return np.array(v),np.array(uv),np.array(out)
def want(A,B,M,md):
    err=np.linalg.norm(M-(A+B)/2,axis=-1); x,y,z=abs(M[...,0]),M[...,1],M[...,2]; ln=np.linalg.norm(A-B,axis=-1); hd=y>134.2
    line=np.interp(x,[0,3.4,5.0,6.2,7.0,7.8,8.6],[154.0,154.0,152.6,150.8,149.4,148.4,147.6]); bare=hd&(y<line-.3)&(z>-3.5); ear=(x>7.4)&(z<1.8+earmove.D); col=(y>125.5)&(y<134.2)&(x<12.5)&(z>-3.2); return np.where(hd,bare&(err>np.where((x<3.4)&(y<137.4)&(z>4.),.007,np.where(ear,.018,.026))),err>np.where(col,.022,.10))   # collar bones: finer, they are small forms
def build(X=None):
    G=pickle.load(open('skin3.pkl','rb')); G=dict(G,X=G['X'] if X is None else X); W=pickle.load(open('rig2.pkl','rb'))['W']; U=pickle.load(open('skinuv2.pkl','rb'))['charts']; S=Skin(G); W2=np.maximum(np.asarray(S.op@W),0); W2/=W2.sum(1,keepdims=True); W2[:S.n]=W; out={}
    for part in ('face','body'):
        src=[];uv=[];T=[];off=0;ch=[]
        for k,c in enumerate(U):
            if c['out']!=part: continue
            v,t,f=refine(S,c['v'],c['ids'],c['faces'],c['sheet'],None if G.get('newface') else want)
            for side in (0,1): s=v if side==0 else S.mirror[v]; src.append(s); uv.append(t); T.append((f if side==0 else f[:,::-1])+off); off+=len(s); ch.append(np.full(len(s),k))
        src=np.concatenate(src); out[part]=dict(name=part,V=S.V[src],N=S.N[src],uv=np.concatenate(uv),T=np.concatenate(T),W=W2[src],src=src,chart=np.concatenate(ch),cm=[c['cm'] for c in U if c['out']==part][0])
    return out,S
if __name__=='__main__':
    o,_=build()
    for k,v in o.items(): t=v['T']; fn=np.cross(v['V'][t[:,1]]-v['V'][t[:,0]],v['V'][t[:,2]]-v['V'][t[:,0]]); print(k,len(v['V']),'verts',len(t),'tris; against normals',((fn*v['N'][t].mean(1)).sum(1)<0).sum(),'uv',v['uv'].min().round(3),v['uv'].max().round(3),'zero area',(np.linalg.norm(fn,axis=1)<1e-7).sum())
