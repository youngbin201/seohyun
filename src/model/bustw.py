"""which points go with the bust: one field over the body, read by skin, bra and hoodie alike, so the layers cannot slide through each other.
The lower and foremost part follows fully, towards collar bone, breastbone and arm pit the share runs out softly. Cloth that hangs down from the foremost place swings along and calms down towards the hem"""
import pickle,numpy as np
from scipy.spatial import cKDTree
from mesh2 import cc,tris
from body import BONES
from sculpt import st
IL,IR,IC=BONES.index('breastL'),BONES.index('breastR'),BONES.index('upperChest')
def field():
    """points of the finer body and her left share there"""
    D=pickle.load(open('fig3.pkl','rb')); X,Q,m=D['X'],D['Q'],D['m']; M,Q2=cc(len(X),Q); y=X[:,1]; w=D['wb']*(.26+.74*st(127.6,116.3,y))*(X[:,0]>0); P=M@X; w=np.asarray(M@w); F=tris(P,Q2); k=(P[:,1]>98)&(P[:,1]<132)&(P[:,2]>-6); ed=np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]; ed=ed[k[ed].all(1)]
    for _ in range(14): s=np.zeros(len(P)); c=np.zeros(len(P)); np.add.at(s,ed[:,0],w[ed[:,1]]); np.add.at(s,ed[:,1],w[ed[:,0]]); np.add.at(c,ed[:,0],1); np.add.at(c,ed[:,1],1); w=np.where(c>0,.5*w+.5*s/np.maximum(c,1),w)
    k&=(P[:,2]>-3); return P[k],w[k]
def share(V,P,w,sg):
    """her left (sg=1) or right share at the places V, from the nearest skin"""
    d,i=cKDTree(P*[sg,1,1]).query(V,k=6); a=1/(d+.05)**2; return (w[i]*a).sum(1)/a.sum(1)
def put(W,a,b):
    t=np.clip(a+b,0,.97); f=t/np.maximum(a+b,1e-9); a,b=a*f,b*f; R=W.copy(); R[:,[IL,IR]]=0; s=R.sum(1); q=s<1e-3; R[q]=0; R[q,IC]=1; s=np.where(q,1.,s); R*=((1-a-b)/s)[:,None]; R[:,IL]=a; R[:,IR]=b; return R
def rebreast(M,log=True):
    P,w=field(); top=P[:,2].argmax(); yf=P[top,1]; out={}
    for k in ('body','bra','hoodie'):
        m=M[k]; V=m['V']; s=[]; near=(V[:,1]>88)&(V[:,1]<131)&(V[:,2]>-4)&(abs(V[:,0])<17)
        if k=='hoodie': near&=m['part']<6
        for sg in (1,-1):
            a=np.zeros(len(V)); q=V[near]
            if k!='hoodie': a[near]=share(q,P,w,sg)
            else:
                d,_=cKDTree(P).query(q); b=share(q,P,w,sg)*np.exp(-(np.maximum(d-1.5,0)/4.5)**2); f=q.copy(); f[:,1]=yf-.6; f[:,2]=np.maximum(q[:,2],8.); h=share(f,P,w,sg)*st(87.,yf-1.,q[:,1])*st(1.,7.,q[:,2]); a[near]=np.where(q[:,1]<yf,np.maximum(b,.92*h),b)
            if k=='bra': a*=1-np.exp(-(V[:,0]/2.4)**4)*(V[:,2]>6)*(1-st(108.8,117.6,V[:,1]))      # the cloth that spans the valley gives way over its whole height, not in one crease above the band
            s.append(a)
        if k=='hoodie':      # calm over the cloth; parts that lie on each other get the same share
            i=np.where(near)[0]; t=cKDTree(V[i]); g=t.query_ball_point(V[i],2.4); s=[np.where(near,0,a) for a in s] if 0 else s
            for z in range(2):
                a=s[z]; b=a.copy(); b[i]=[np.average(a[i[j]],weights=np.exp(-((V[i[j]]-V[i[n]])**2).sum(1)/2.6)) for n,j in enumerate(g)]; s[z]=b
        m['W']=put(m['W'],*s); a=s[0]; q=a>.5; out[k]=(round(float(a.max()),2),int(q.sum()),V[q].mean(0).round(1).tolist() if q.any() else None)
    if log: print('share of the bust bones: largest, points over one half, their middle',out)
    return M
if __name__=='__main__':
    P,w=field(); print('field',len(P),w.max().round(2)); i=np.argsort(-w)[:1]; c=(P*(w**2)[:,None]).sum(0)/(w**2).sum(); print('weighted middle of the moving skin',c.round(2),'foremost',P[P[:,2].argmax()].round(2)); from extras2 import load; rebreast(load())
