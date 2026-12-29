"""eyelid border: the smooth surface pulls the outer corner in by a quarter centimetre, so the cage is moved until the surface itself meets the drawn border; works on skin3.pkl after earfix.py"""
import pickle,numpy as np; from headB import *; from mesh2 import cc; from facerig2 import limit_op; from scipy.spatial import cKDTree
def run(show=True):
    H=pickle.load(open('h2.pkl','rb'))['H']; G=pickle.load(open('skin3.pkl','rb')); XS,Q,ix=G['X'],G['Q'],G['mp']; L=limit_op(len(XS),Q); X=XS[ix].copy(); X0=X.copy(); a,b=split_eye(H.X1,H.eyeL1); f=lambda x,y:np.stack([np.ones_like(x),x-4.2,(x-4.2)**2,y-144.4,(y-144.4)*(x-4.2),(y-144.4)**2],1); V=(L@XS)[ix]; p=V[H.eyeL1]; cf=np.linalg.lstsq(f(p[:,0],p[:,1]),p[:,2],rcond=None)[0]; lid=lambda P:f(P[:,0],P[:,1])@cf
    lp=np.r_[a,b]; ed=np.zeros(len(X),bool); ed[lp]=True; dist=lambda P:np.min(np.linalg.norm(P[:,None]-V[lp][None],axis=2),axis=1); near=np.where((X[:,0]>.8)&(X[:,1]>141.5)&(X[:,1]<148)&(X[:,2]>2)&~ed)[0]; dn=dist(V[near]); wn=np.exp(-(dn/.55)**2); 
    for it in range(14):
        V=(L@XS)[ix]; D=np.zeros((len(X),2)); 
        for q,c in ((a,EYE_UP),(b,EYE_LO)): D[q]=at(c,arcs(V[q]))-V[q][:,:2]
        D[a[0]]=D[b[0]]=.5*(D[a[0]]+D[b[0]]); D[a[-1]]=D[b[-1]]=.5*(D[a[-1]]+D[b[-1]]); e=np.linalg.norm(D[lp],axis=1).max()
        if show and it in(0,3,7,13): print(it,'largest distance surface to drawn border',e.round(3))
        w=np.exp(-(np.linalg.norm(V[near][:,None]-V[lp][None],axis=2)/.45)**2)+1e-9; D[near]=(w@D[lp])/w.sum(1,keepdims=True)*wn[:,None]; S_=np.r_[lp,near]; P=X[S_].copy(); Pn=P.copy(); Pn[:,:2]+=.85*D[S_]; Pn[:,2]+=lid(Pn)-lid(P); X[S_]=Pn; m=H.m1; k=X[:,0]>.5; X[m[k]]=X[k]*[-1,1,1]; XS[ix]=X
    print('cage moved by up to',np.linalg.norm(X-X0,axis=1).max().round(2)); G['X']=XS; pickle.dump(G,open('skin3.pkl','wb')); return G
if __name__=='__main__': run()
