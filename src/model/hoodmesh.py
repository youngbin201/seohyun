"""the hoodie as it is exported: one mesh (shell level 1 with level 2 normals, hood, folded edges, cords) with sheet coordinates, weights and a part number"""
from full import *; from uvtool import quads2tri; import ao
PART=dict(front=0,back=1,sleeveL=2,sleeveR=3,hoodL=4,hoodR=4,liningL=5,liningR=5)
def build():
    import cords; o=cords.remake(pickle.load(open('hoodie3.pkl','rb'))); U=pickle.load(open('hooduv.pkl','rb')); cw=pickle.load(open('clothw.pkl','rb')); n1=o['n1']; SZ=max(U['W'],U['H']); X=o['X2'][:n1]; N=o['N2'][:n1]; h=o['hood']; hf=tris(h['V'],h['Q']); HN=normals(h['V'],hf); a=np.arange(h['n']); b=a+(h['m']-1)*h['n']; e=HN[a]+HN[b]; e/=np.maximum(np.linalg.norm(e,axis=1,keepdims=True),1e-9); HN[a]=e; HN[b]=e
    T1=o['H']['T1']; from uv_hoodie import corners; cc_=corners(o['corn']); M=dict(V=[],N=[],uv=[],W=[],part=[],F=[],row=[],Q=[],src=[]); off=0
    def add(V,N_,uv,W,part,Q,row,F=None,src=None):
        nonlocal off; n=len(V); M['V'].append(V); M['N'].append(N_); M['uv'].append(uv/SZ); M['W'].append(W); M['part'].append(np.full(n,part)); M['Q'].append(Q+off); M['F'].append((tris(V,Q) if F is None else F)+off); M['row'].append(row); M['src'].append(np.full(n,-1) if src is None else src); off+=n
    for c in U['charts']:
        k=c['name']
        if k in PART:
            hood=PART[k]>=4; P,N_,W=(h['V'],HN,cw['hood']) if hood else (X,N,cw['shell']); v=c['v']; Q=c['ids']; n=len(v)
            if hood: row=np.stack([v//h['n'],v%h['n']],1).astype(float)
            else: q=c['faces']; row=np.zeros((n,2)); j,i=cc_[q,:,0],cc_[q,:,1]; t=T1[q,0]; r=np.where((t==2)|(t==3),13,0)[:,None]+j; i=np.where(k[:3]=='sle',np.where((i.mean(1)[:,None]>8)&(k[:3]=='sle'),i-16,i),i*np.where(T1[q,3]==0,1,-1)[:,None]); row[Q.ravel()]=np.stack([r.ravel(),i.ravel()],1)
            add(P[v],N_[v],c['sheet'],W[v],PART[k],Q,row,src=v if not hood else None)
        elif k[:3]=='lip':
            nm,l,R=[z for z in o['lips'] if z[0]==k[4:]][0]; r_,m=c['n']; P=[X[l]]+R; V=np.concatenate([np.r_[p,p[:1]] for p in P]); W=np.tile(np.r_[cw['shell'][l],cw['shell'][l][:1]],(r_,1)); f=tris(V,c['ids']); Q=c['ids']
            nn=normals(V,f); mid=V.mean(0); s=slice(2*m,3*m)
            # inner side looks towards the middle of the opening
            if (nn[s]*(V[s]-mid)).sum()>0: Q=Q[:,::-1]; f=f[:,::-1]; nn=-nn
            wrap=np.arange(r_)*m; e=nn[wrap]+nn[wrap+m-1]; e/=np.linalg.norm(e,axis=1,keepdims=True); nn[wrap]=e; nn[wrap+m-1]=e; nn[:m]=np.r_[N[l],N[l][:1]]; add(V,nn,c['sheet'],W,6,Q,np.stack([np.repeat(np.arange(r_),m),np.tile(np.arange(m),r_)],1).astype(float),f)
        else:
            sg=int(k[4:]); q=o['cords'][sg]; n_,m=c['n']; g=np.arange(n_*6).reshape(n_,6); g=np.c_[g,g[:,0]].ravel(); V=q['V'][g]; Q=c['ids']; f=tris(V,Q); nn=normals(V,f); a_=np.arange(n_)*7; e=nn[a_]+nn[a_+6]; e/=np.maximum(np.linalg.norm(e,axis=1,keepdims=True),1e-9); nn[a_]=e; nn[a_+6]=e
            ctr=V.reshape(n_,7,3)[:,:6].mean(1); 
            if (nn*(V-np.repeat(ctr,7,0))).sum()<0: Q=Q[:,::-1]; f=f[:,::-1]; nn=-nn
            add(V,nn,c['sheet'],None,7 if sg>0 else 8,Q,np.stack([np.repeat(np.asarray(q['s']),7),q['tip'][g].astype(float)],1),f)
    nb=len(BONES); M['W']=[np.zeros((len(v),nb)) if w is None else w for v,w in zip(M['V'],M['W'])]; r={k:np.concatenate(v) for k,v in M.items()}; r['W'][r['part']>=7,BONES.index('upperChest')]=1; r['SZ']=SZ; r['cords']=o['cords']; return r
if __name__=='__main__':
    m=build(); print({k:v.shape for k,v in m.items() if hasattr(v,'shape')},'tris',len(m['F']),'uv',m['uv'].min(0),m['uv'].max(0)); print('nan',np.isnan(m['W']).any(),np.isnan(m['N']).any()); fn=np.cross(m['V'][m['F'][:,1]]-m['V'][m['F'][:,0]],m['V'][m['F'][:,2]]-m['V'][m['F'][:,0]]); fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12); d=(fn*m['N'][m['F']].mean(1)).sum(1); print('normals against faces',[(p,round(float((d[m['part'][m['F'][:,0]]==p]<0).mean()),3)) for p in range(9)]); pickle.dump(m,open('hoodmesh.pkl','wb'))
