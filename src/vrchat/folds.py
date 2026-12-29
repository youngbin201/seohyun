"""VRChat, step 1b: finds where the sleeves fold over themselves in any of the motions; there the outline gets no width (vertex colour, R), so that its colour does not show in the crease. Run from ../model after model.py"""
import sys; sys.argv=sys.argv[:1]; sys.path[:0]=['.','../export','../vrchat']
import pickle,numpy as np, look
from look import C,B,at,A,local
O=np.array([b['O'] for b in B]); X0=np.array([b['pos'] for b in B]); off=np.array([O[at[b['parent']]].T@(b['pos']-X0[at[b['parent']]]) if b['parent'] else b['pos'] for b in B])
def pose(a,f):
    L=local(a,f); G=[None]*len(B); p=np.zeros((len(B),3))
    for i,b in enumerate(B):
        k=at.get(b['parent']); G[i]=L[i] if k is None else G[k]@L[i]; p[i]=off[i] if k is None else p[k]+G[k]@off[i]
    G=np.array(G)@np.swapaxes(O,1,2); return G,p-np.einsum('bij,bj->bi',G,X0)
def skin(p,G,t): V=p['V']; M=np.einsum('vk,vkij->vij',p['W'],G[p['J']]); return np.einsum('vij,vj->vi',M,V)+np.einsum('vk,vki->vi',p['W'],t[p['J']]),np.einsum('vij,vj->vi',M,p['N'])
if __name__=='__main__':
    ps=[p for p in C['parts'] if p['obj']=='Hoodie']; bad=[np.zeros(len(p['V'])) for p in ps]
    for a in A.values():
        for f in np.linspace(0,len(a['t'])-1,4).astype(int):
            G,t=pose(a,f)
            for p,b in zip(ps,bad): v,n=skin(p,G,t); T=p['T']; g=np.cross(v[T[:,1]]-v[T[:,0]],v[T[:,2]]-v[T[:,0]]); m=n[T].mean(1); c=(g*m).sum(1)/(np.linalg.norm(g,axis=1)*np.linalg.norm(m,axis=1)+1e-12); b[np.unique(T[c<-.1])]=1
    cord=[i for i,b in enumerate(B) if b['name'].startswith('String')]
    for p,b in zip(ps,bad):
        b[(p['W']*np.isin(p['J'],cord)).sum(1)>.01]=0; key=np.unique(np.round(p['V']*1e5).astype(int),axis=0,return_inverse=True)[1].ravel(); n=key.max()+1; T=p['T']; x=np.zeros(n); np.maximum.at(x,key,b); e=np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]; e=key[e]
        for w in(1.,1.,.55): y=x.copy(); np.maximum.at(y,e[:,0],x[e[:,1]]*w); np.maximum.at(y,e[:,1],x[e[:,0]]*w); x=y
        x=x[key]; x[(p['W']*np.isin(p['J'],cord)).sum(1)>.01]=0; p['col']=1-x; print(p['obj'],'points in folds',int(b.sum()),'without outline',int((p['col']<.01).sum()),'of',len(b))
    pickle.dump(C,open('../vrchat/build/vrc.pkl','wb'))
