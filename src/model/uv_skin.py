"""sheets for the skin: one half of the body is laid out and mirrored. head on its own sheet; front, back, arm outside, arm inside on the other"""
from uvtool import *; from mesh2 import *; import pickle,sys,cv2
from body import BONES
from scipy.sparse.csgraph import connected_components
def adjacency(Q):
    n=len(Q); e=np.sort(np.stack([Q,np.roll(Q,-1,1)],-1).reshape(-1,2),1); f=np.repeat(np.arange(n),4); o=np.lexsort((e[:,1],e[:,0])); e,f=e[o],f[o]; s=(e[1:]==e[:-1]).all(1); a,b=f[:-1][s],f[1:][s]; return sp.coo_matrix((np.ones(2*len(a)),(np.r_[a,b],np.r_[b,a])),shape=(n,n)).tocsr()
def clean(l,A,part,it=6):
    """majority vote and removal of islands: every label stays in one piece inside its part"""
    l=l.copy(); K=l.max()+1
    for _ in range(it): c=np.stack([np.asarray(A@(l==k).astype(float)).ravel()+1.2*(l==k) for k in range(K)],1); same=np.stack([part==part_of[k] for k in range(K)],1); l=np.where(same,c,-1).argmax(1)
    for _ in range(8):
        ch=False
        for k in range(K):
            i=np.where(l==k)[0]; n,c=connected_components(A[i][:,i],directed=False)
            if n>1:
                big=np.bincount(c).argmax(); bad=i[c!=big]; o=np.stack([np.asarray(A[bad]@(l==j).astype(float)).ravel() if j!=k else np.full(len(bad),-1.) for j in range(K)],1); m=o.max(1)>0; l[bad[m]]=o[m].argmax(1); ch=ch or m.any()
        if not ch: break
    return l
part_of=[0,1,1,2,2,3,3,1]   # head | front, back | arm outside, inside | leg front, back | underside of the chest
NAMES=['head','front','back','armO','armI','legF','legB','under']
def under(c):
    """the full lower part of the chest gets a piece of its own (laid flat together with the ribs it would lie on top of them); its border runs under the cotton cup"""
    from lower import NECK_B,ARM_B; from scipy.spatial import cKDTree
    D=pickle.load(open('fig3.pkl','rb')); w=D['wb'][cKDTree(D['X']).query(c,k=4)[1]].mean(1); X_=abs(c[:,0]); ph=np.degrees(np.arctan2(X_,c[:,2])); return (w>.72)&(np.minimum(np.minimum(NECK_B(X_),ARM_B(ph)),125.)-c[:,1]>1.5)&(c[:,2]>3.2)
def build():
    G=pickle.load(open('skin3.pkl','rb')); X,Q,hd=G['X'],G['Q'],G['hd']; W=pickle.load(open('rig2.pkl','rb'))['W']; ar=np.array([any(b.startswith(p) for p in ('upperArm','lowerArm','hand','thumb','index','middle','ring','pinky')) for b in BONES]); wa=W[:,ar].sum(1); lg=np.array([any(b.startswith(p) for p in ('thigh','calf','foot','toes')) for b in BONES]); wl=W[:,lg].sum(1); left=X[Q][:,:,0].mean(1)>0; q=np.where(left)[0]; QL=Q[q]; A=adjacency(QL); F=tris(X,Q); N=normals(X,F); fn=N[QL].mean(1); fn/=np.linalg.norm(fn,axis=1,keepdims=True); c=X[QL].mean(1)
    part=np.where(hd[QL].all(1),0,np.where(wa[QL].mean(1)>.5,2,np.where(wl[QL].mean(1)>.5,3,1))); d=np.array([40.26-12.05,90.6-125.24,0]); d/=np.linalg.norm(d); out=np.array([-d[1],d[0],0]); s=(c-[12.05,125.24,0])@d
    # hands: the flat side is measured, the forearm turns towards it
    h=np.where((part==2)&(s>47))[0]; pts=c[h]; n_=np.linalg.svd(pts-pts.mean(0),full_matrices=False)[2][2]; n_=n_*np.sign(n_@out); print('hand normal',n_.round(2),'arm outside',out.round(2)); w=np.clip((s-30)/14,0,1)[:,None]; ax=out*(1-w)+n_*w; ax/=np.linalg.norm(ax,axis=1,keepdims=True)
    foot=c[:,1]<6; fr=np.where(foot,fn[:,1]*1.1+.38+.8*fn[:,2],fn[:,2]+.02); l=np.where(part==0,0,np.where(part==1,np.where(fr>0,1,2),np.where(part==2,np.where((fn*ax).sum(1)>0,3,4),np.where(fr>0,5,6)))); l=np.where((part==1)&under(c),7,l); l=clean(l,A,part)
    print('quads',np.bincount(l)); lab=l; charts=[]; H=pickle.load(open('h2.pkl','rb'))['H']
    for k,nm in enumerate(NAMES):
        i=np.where(lab==k)[0]; P=X[QL[i]]; x,y,z=P[...,0],P[...,1],P[...,2]
        if nm=='head': a=np.arctan2(x,z+1.); r=9.; u0=np.stack([a*r,y+0*z],-1)
        elif nm in('front','legF'): u0=np.stack([x-np.where(y<84,8.4,0)*0,np.where(y>9,y,y-np.maximum(z-1,0)*np.clip((9-y)/5,0,1))],-1)
        elif nm in('back','legB'): u0=np.stack([-x,np.where(y>4,y,4-(z+7))],-1)
        else: t=(P-[12.05,125.24,0])@d; sg=1 if nm=='armO' else -1; u0=np.stack([z*sg,-t],-1)
        ids,vv,uv0=chart(QL[i],np.zeros((len(i),4),int),u0); T=quads2tri(ids); T=T[(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]; Pv=X[vv]
        if nm=='head': sc=.42+.58*np.clip((Pv[:,2]+1.)/4,0,1)*np.clip((156.5-Pv[:,1])/4,0,1); it=400
        else: sc=np.ones(len(vv)); it=300
        uv=arap(Pv,T,uv0,it,scale=sc); s_,fl=quality(Pv,T,uv); uv=upright(uv,Pv,(0,1,0)); print(nm,len(vv),'stretch',np.percentile(s_,[1,50,99]).round(2),'flipped',fl,'size',np.ptp(uv,axis=0).round(1)); charts.append(dict(name=nm,faces=q[i],ids=ids,v=vv,uv=uv))
    return charts,X,Q,G['m']
if __name__=='__main__':
    C,X,Q,m=build(); O=[]
    for grp,W,out in ((C[:1],None,'face'),(C[1:],None,'body')):
        if W is None:
            best=None
            for W_ in (np.arange(18,60,2.) if out=='face' else np.arange(64,130,4.)):
                try: P,h=bitpack([(c['uv'],c['ids'],(0,1,2,3)) for c in grp],W_,.35 if out=='face' else .6,res=2)
                except Exception: continue
                if P and all(p is not None for p in P) and (best is None or max(W_,h)<best[0]): best=(max(W_,h),W_,h,P)
            sz,W_,h,P=best; print(out,'sheet',round(sz,1),'cm ->',round(2048/sz,1),'px/cm at 2048')
        for c,p in zip(grp,P): c['sheet']=p/sz; c['out']=out; c['cm']=sz
        im=np.full((1100,1100,3),255,np.uint8)
        for c in grp:
            q_=np.stack([c['sheet'][:,0]*1100,(1-c['sheet'][:,1])*1100],1)
            for f in c['ids']: cv2.polylines(im,[np.round(q_[f]*8).astype(np.int32)],True,(120,90,60),1,cv2.LINE_AA,3)
        O.append(im)
    pickle.dump(dict(charts=C),open('skinuv2.pkl','wb')); cv2.imwrite('../out/r/uvs.png',np.hstack(O))
