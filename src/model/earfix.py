"""ears turned out a little and set at the height of the drawing (visible from y 142 to 145.3, reaching |x| 9.62), so that they show between side lock and back hair; skin3a.pkl -> skin3.pkl"""
import pickle,numpy as np,sys; from mesh2 import tris; from sculpt import umbrella,fill,st; from scipy.spatial import cKDTree
def ear_mask(X,Q):
    L=umbrella(len(X),Q); x,y,z=X.T; inn=(abs(x)>6.6)&(np.hypot((y-143.6)/3.3,(z+.9)/3.0)<1); sh=fill(X,L,inn); d=np.linalg.norm(X-sh,axis=1)*inn; w=st(.10,.50,d)*inn
    for i in range(3): w=np.maximum(L@w,w*(d>.4)) if i<2 else L@w
    return np.clip(w,0,1),d,sh
def turned(X,w,ang=10.5,grow=(1.02,1.05),down=.05):
    s=np.sign(X[:,0]); P=np.c_[abs(X[:,0]),X[:,1:]]; pv=np.array([7.72,143.6,.35]); q=P-pv; q[:,1]*=grow[0]; q[:,2]*=grow[1]; a=np.radians(ang)*st(.3,-1.6,q[:,2]); c,n=np.cos(a),np.sin(a); r=np.c_[q[:,0]*c-q[:,2]*n,q[:,1]-down,q[:,2]*c+q[:,0]*n]+pv; O=P+(r-P)*w[:,None]; O[:,0]*=np.where(s==0,1,s); return O
if __name__=='__main__':
    G=pickle.load(open('skin3a.pkl','rb')); X,Q=G['X'],G['Q']; w,d,_=ear_mask(X,Q); print('points',(w>.01).sum(),'full',(w>.95).sum()); Y=turned(X,w); G['X']=Y; G['ear']=w; e=w>.5
    for a in np.arange(146,141,-.5): q=e&(abs(Y[:,1]-a)<.3)&(Y[:,0]>0); print(a,Y[q][:,0].max().round(2) if q.any() else None,end=' | ')
    print('\near y',Y[e][:,1].min().round(2),Y[e][:,1].max().round(2),'z',Y[e][:,2].min().round(2),Y[e][:,2].max().round(2)); m=cKDTree(Y).query(Y*[-1,1,1])[0].max(); print('mirror error',m); pickle.dump(G,open('skin3.pkl','wb'))
