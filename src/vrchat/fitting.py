"""VRChat, step 4: the body for people who make clothes: same skeleton, weights and shape as the avatar, wearing plain grey full-body tights (cloth bridges the hollows), with tape lines like a dress form
-> build/fitting.pkl and build/fit/fitting_albedo.png. Run from ../model"""
import os,pickle,cv2,numpy as np,scipy.sparse as sp
C=pickle.load(open('../vrchat/build/vrc.pkl','rb')); p=next(p for p in C['parts'] if p['obj']=='Body_base'); V,N,T=p['V'].copy(),p['N'],p['T']; ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
_,g=np.unique(np.round(V*1e5).astype(int),axis=0,return_inverse=True); g=g.ravel(); n=g.max()+1; X=np.zeros((n,3)); X[g]=V; Q=np.zeros((n,3)); np.add.at(Q,g,N); Q/=np.linalg.norm(Q,axis=1,keepdims=True); t=g[T]
e=np.r_[t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]; A=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr(); A.data[:]=1; A=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
edge=np.zeros(n,bool); k,c=np.unique(np.sort(e,1),axis=0,return_counts=True); edge[k[c==1].ravel()]=True
X+=Q*.0016; Y=X.copy(); ax=abs(X[:,0]); trunk=(ax<.17)&(X[:,1]>.70)&(X[:,1]<1.27); feet=X[:,1]<.09; w=np.where(edge,0,np.where(trunk,1.,np.where(feet,.9,.25)))
# cloth under tension: it is pulled flat, but it can not go into the body
def normals(Y): f=np.cross(Y[t[:,1]]-Y[t[:,0]],Y[t[:,2]]-Y[t[:,0]]); m=np.zeros((n,3)); [np.add.at(m,t[:,i],f) for i in range(3)]; return m/np.maximum(np.linalg.norm(m,axis=1,keepdims=True),1e-12)
from scipy.spatial import cKDTree
up=np.zeros(n); lim=np.where(trunk,.045,.006)      # only along the skin's normal, so that the points stay where they belong
wt=1/np.maximum(np.linalg.norm(X[e[:,0]]-X[e[:,1]],axis=1),1e-4); A2=sp.coo_matrix((np.r_[wt,wt],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr(); A2=sp.diags(1/np.maximum(np.asarray(A2.sum(1)).ravel(),1e-9))@A2
for i in range(400): Y=X+Q*up[:,None]; up=np.clip(up+((A2@Y-Y)*Q).sum(1)*.6*w,0,lim)
Y=X+Q*up[:,None]
# across the bust and the seat the cloth spans from one side to the other, as on a dress form
from scipy.spatial import ConvexHull
tor=(ax<.175)&~edge; W0=np.zeros(n)
for lo,hi,f in((1.03,1.235,.03),(.80,.93,.03)): W0=np.maximum(W0,ss(lo-f,lo,X[:,1])*(1-ss(hi,hi+f,X[:,1])))
arm=np.zeros(n); a_=[i for i,b in enumerate(C['bones']) if b['name'].startswith(('UpperArm','LowerArm','ShoulderHelper'))]; np.maximum.at(arm,g,(p['W']*np.isin(p['J'],a_)).sum(1)); tor&=arm<.5; Z=Y.copy()
for i in np.where(tor&(W0>0))[0]:
    k=np.where(tor&(abs(Y[:,1]-Y[i,1])<.007))[0]; q=Y[k][:,[0,2]]; h=ConvexHull(q); c=np.array([0.,q[:,1].mean()]); d=Y[i,[0,2]]-c; r=np.linalg.norm(d); d/=r; den=h.equations[:,:2]@d; num=-(h.equations[:,2]+h.equations[:,:2]@c); R=np.min(np.where(den>1e-6,num/np.maximum(den,1e-6),9)); Z[i,[0,2]]=Y[i,[0,2]]+d*max(0,R-r)*.92*W0[i]
Y=Z; k=tor&(W0>.3)
for i in range(12): Y=Y+(A2@Y-Y)*.5*(k*W0)[:,None]
r=np.linalg.norm(Y-X,axis=1); i=np.argsort(-r)[:1]; print('worst at',X[i].round(3)); print('cloth stands off by up to',round(float(np.linalg.norm(Y-X,axis=1).max())*1000,1),'mm'); M=normals(Y); s=np.sign((M*Q).sum(1).mean()); M*=s
S=2048; uv=p['uv']*S; pos=np.zeros((S,S,3),'f4'); hit=np.zeros((S,S),bool)
for a in range(len(T)):
    q=uv[T[a]]; lo=np.floor(q.min(0)).astype(int)-1; hi=np.ceil(q.max(0)).astype(int)+2; lo=np.maximum(lo,0); hi=np.minimum(hi,S); x,y=np.meshgrid(np.arange(lo[0],hi[0])+.5,np.arange(lo[1],hi[1])+.5); d=np.array([q[1]-q[0],q[2]-q[0]]).T; dt=np.linalg.det(d)
    if abs(dt)<1e-9: continue
    b=np.linalg.inv(d)@np.stack([x.ravel()-q[0,0],y.ravel()-q[0,1]]); b0=1-b[0]-b[1]; ok=(b0>-.08)&(b[0]>-.08)&(b[1]>-.08); yy,xx=y.ravel()[ok].astype(int),x.ravel()[ok].astype(int); Pn=Y[g[T[a]]]; pos[yy,xx]=b0[ok,None]*Pn[0]+b[0,ok,None]*Pn[1]+b[1,ok,None]*Pn[2]; hit[yy,xx]=True
x,y,z=pos[...,0],pos[...,1],pos[...,2]; col=np.full((S,S),.60,'f4'); line=lambda d,w:1-ss(w*.6,w*1.2,abs(d)); at={b['name']:b['pos'] for b in C['bones']}
B=at['Breast_end_L'][1]; body=(abs(x)<.18)&(y>.70); L=np.zeros((S,S),'f4')
for h in(B,1.0,.86): L=np.maximum(L,line(y-h,.0011)*body)
L=np.maximum(L,line(np.linalg.norm(pos[...,1:]-at['LowerArm_L'][1:],axis=-1)*0+abs(x)-abs(at['LowerArm_L'][0]),.0011)*(abs(x)>.2)); L=np.maximum(L,line(y-at['LowerLeg_L'][1],.0011)*(y<.7))
rng=np.random.default_rng(1); kn=cv2.GaussianBlur(rng.normal(size=(S,S)).astype('f4'),(0,0),1.1); kn/=kn.std(); col=col*(1+.012*kn)-.24*L; im=np.clip(col*255,0,255).astype(np.uint8); m=hit.astype(np.uint8); im[m==0]=153
os.makedirs('../vrchat/build/fit',exist_ok=True); cv2.imwrite('../vrchat/build/fit/fitting_albedo.png',cv2.merge([im,im,im]))
q=dict(p,obj='FittingBody',mat='Fitting',V=Y[g],N=M[g],morph={},col=None); keep=[b for b in C['bones'] if not b.get('chain') and not b['name'].startswith(('Hair_','String'))]; idx={b['name']:i for i,b in enumerate(keep)}; q['J']=np.vectorize(lambda j:idx.get(C['bones'][j]['name'],0))(p['J'])
pickle.dump(dict(bones=keep,parts=[q],tex='../vrchat/build/fit/',mats=dict(Fitting='fitting'),con=C['con'],name=C['name']),open('../vrchat/build/fitting.pkl','wb')); print('fitting body',len(q['T']),'triangles',len(keep),'bones')
