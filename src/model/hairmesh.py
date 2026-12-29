"""hair for export: every lock with a painted strand pattern (sheet of 8 columns), soft normals, chains and weights"""
import pickle,numpy as np
import hairD; from hairD import build_hair,Lock,st; from mesh2 import normals
from scipy.spatial import cKDTree
unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
NC=8
def surface_uv(S,P,step=1):
    """nearest place on a guide surface: u across, v along"""
    G=S.P; nu,nv=G.shape[:2]; d,i=cKDTree(G.reshape(-1,3)).query(P); return (i//nv)/(nu-1),(i%nv)/(nv-1),d
def chain(S,u,v0,n):
    v=np.linspace(v0,1,n+1); return S.p(np.full(n+1,float(u)),v)
def v_at(S,u,y):
    """length parameter where the guide falls below height y on its way down"""
    v=np.linspace(0,1,400); q=S.p(np.full(400,float(u)),v)[:,1]; k=int(np.argmax(q)); i=np.where(q[k:]<y)[0]; return v[k+i[0]] if len(i) else .9
def rig(L_):
    C=[]; SB=L_['back']
    for k,u in enumerate(np.linspace(.035,.965,9)): v0=v_at(SB,u,146.5); C.append(dict(name=f'hairBack{k+1}',fam='back',S='back',u=u,v0=v0,P=chain(SB,u,v0,7)))
    for sg,X in ((1,'L'),(-1,'R')):
        S=L_['side'+str(sg)]
        for j,u in enumerate((.22,.70)): v0=v_at(S,u,148.5); C.append(dict(name=f'hairSide{j+1}{X}',fam='side'+X,S='side'+str(sg),u=u,v0=v0,P=chain(S,u,v0,8)))
        S=L_['sbang'+str(sg)]; v0=v_at(S,.55,152.); C.append(dict(name=f'hairCheek{X}',fam='cheek'+X,S='sbang'+str(sg),u=.55,v0=v0,P=chain(S,.55,v0,3)))
    S=L_['bang']
    for j,u in enumerate((.17,.5,.83)): v0=v_at(S,u,152.8); C.append(dict(name=f'hairBang{j+1}',fam='bang',S='bang',u=u,v0=v0,P=chain(S,u,v0,3)))
    return C
def spline(t,nb):
    """quadratic B-spline over the bones of one chain -> three (index, weight); index -1 = head"""
    u=np.clip(t-.5,-2,nb-1); j=np.round(u).astype(int); f=u-j; cl=lambda q:np.where(q<0,-1,np.minimum(q,nb-1)); return [(cl(j-1),.5*(.5-f)**2),(cl(j),.75-f*f),(cl(j+1),.5*(.5+f)**2)]
def build():
    C,L_=build_hair(); R=rig(L_); fl=[c for c in C if c.name=='fly' and c.C[:,1].max()<158.5]
    for i,c in enumerate(fl): n=c.n_; k=np.round(np.linspace(0,n-1,6)).astype(int); R.append(dict(name=f'hairFly{i+1}',fam='fly',lock=c,P=c.C[k]))
    off={}; o=1
    for c in R: off[c['name']]=o; o+=len(c['P'])-1
    rng=np.random.default_rng(5); M=dict(V=[],N=[],uv=[],W=[],T=[],tan=[],h=[],fam=[]); base=0; last=-1
    for c in C:
        n=len(c.P); W=np.zeros((n,o)); fam=c.name; sg=1 if c.C[-1,0]>0 else -1
        if fam=='fly':
            r=[q for q in R if q.get('lock') is c]
            if r: nb=len(r[0]['P'])-1; t=c.L/c.len*nb; [np.add.at(W,(np.arange(n),np.where(i<0,0,off[r[0]['name']]+i)),w) for i,w in spline(t,nb)]
            else: W[:,0]=1
        else:
            key={'back':'back','inner':'inner','bang':'bang','sideL':'side1','sideR':'side-1','sbangL':'sbang1','sbangR':'sbang-1'}[fam]; S=L_[key]; u,v,d=surface_uv(S,c.P); u=u.reshape(c.n_,c.m).mean(1).repeat(c.m)*.35+u*.65; ch=[q for q in R if q.get('S')==('back' if key=='inner' else key)]; U=np.array([q['u'] for q in ch]); k=np.clip(np.searchsorted(U,u)-1,0,max(len(ch)-2,0)); f=np.clip((u-U[k])/np.maximum((U[np.minimum(k+1,len(ch)-1)]-U[k]),1e-6),0,1) if len(ch)>1 else np.zeros(n); f=f*f*(3-2*f)
            for a in range(len(ch)):
                q=ch[a]; w=np.where(k==a,1-f,0)+(np.where((k+1==a),f,0) if len(ch)>1 else 0); nb=len(q['P'])-1
                if key=='inner': y=c.P[:,1]; P=q['P']; t=np.interp(-y,-P[:,1],np.arange(nb+1)); t=np.where(y>P[0,1],(P[0,1]-y)/3.,t)
                else: t=(v-q['v0'])/(1-q['v0'])*nb
                for i,ww in spline(t,nb): np.add.at(W,(np.arange(n),np.where(i<0,0,off[q['name']]+i)),ww*w)
        t=np.r_[c.Q[:,[0,1,2]],c.Q[:,[0,2,3]]]; N=unit(c.Ns*.6+.4*normals(c.P,t)); g=np.arange(n).reshape(c.n_,c.m); D=np.gradient(c.P.reshape(c.n_,c.m,3),axis=0).reshape(-1,3); D=unit(D-(D*N).sum(1,keepdims=True)*N)
        strand_=c.m==3; col=NC-1 if strand_ else rng.integers(0,NC-1); col=(col+1)%(NC-1) if (col==last and not strand_) else col; last=col; flip=rng.random()<.5 and not strand_; a=(c.a+1)/2; a=1-a if flip else a; e=np.where(c.back>.5,.18+.64*a,.012+.976*a); uv=np.stack([(col+e)/NC,1-c.L/max(c.len,1e-6)*.985-.0075],1)
        inner=np.where((c.back>.5)|(c.tone<-.9),1.,0.)*st(8.5,7.3,abs(c.P[:,0])); fid=dict(back=0,inner=1,sideL=2,sideR=2,sbangL=3,sbangR=3,bang=4,fly=5)[fam]
        M['V'].append(c.P); M['N'].append(N); M['uv'].append(uv); M['W'].append(W); M['T'].append(t+base); M['tan'].append(D); M['h'].append(np.stack([np.where(((c.back>.5)|(fam=='inner'))&(fam!='fly'),0.,np.clip(.5+.5*max(c.tone,0.),0,1)),inner,np.full(n,rng.random()),c.L/max(c.len,1e-6)],1)); M['fam'].append(np.full(n,fid)); base+=n
    r={k:np.concatenate(v) for k,v in M.items()}; r.update(name='hair',C=R,off=off,n=o); return r
if __name__=='__main__':
    m=build(); print({k:v.shape for k,v in m.items() if hasattr(v,'shape')}); print(len(m['C']),'chains',m['n']-1,'bones; influences',(m['W']>1e-3).sum(1).max(),'sum',m['W'].sum(1).min().round(4),m['W'].sum(1).max().round(4)); pickle.dump({k:([{a:b for a,b in c.items() if a not in('lock',)} for c in v] if k=='C' else v) for k,v in m.items()},open('hairmesh.pkl','wb'))
    for c in m['C']: print(c['name'],c['P'][0].round(1),c['P'][-1].round(1),end=' | ')
