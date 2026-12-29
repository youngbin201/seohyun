"""puts the new figure into the character: skin3.pkl (skin), rig2.pkl + data/skin.pkl (joints, weights), b4.pkl (body the underwear is cut from)"""
import tools, pickle, numpy as np
from mesh2 import *
if __name__=='__main__':
    D=pickle.load(open('fig4.pkl','rb')); G=pickle.load(open('../start/skin3_boxy.pkl','rb')); r=pickle.load(open('../start/rig2_boxy.pkl','rb')); b=pickle.load(open('../start/b3_boxy.pkl','rb')); X=D['X']; assert X.shape==G['X'].shape
    e=np.linalg.norm(X-G['X'],axis=1); hd=X[:,1]>135; print('head moved by',e[hd].max().round(4),'body mean',e[~hd].mean().round(2),'max',e[~hd].max().round(2)); print('mirror error',abs(X-X[G['m']]*[-1,1,1]).max().round(5))
    G.update(X=X,F=tris(X,G['Q']),figure='slender'); pickle.dump(G,open('skin3o.pkl','wb')); J=D['J']; W=D['W62']; assert not np.isnan(W).any(); pickle.dump(dict(joints=J,parent=r['parent'],tails=r['tails'],W=W),open('rig2o.pkl','wb')); pickle.dump(dict(joints=J,parent=r['parent'],tails=r['tails']),open('../data/skin.pkl','wb')); pickle.dump(dict(b,X=X),open('b4.pkl','wb'))
    from body import BONES
    i=BONES.index('breastL'); w=W[:,i]; print('breast weight max',w.max().round(2),'points >.5',(w>.5).sum(),'their middle',X[w>.5].mean(0).round(1),'joint',J['breastL']); print({k:J[k+'L'].round(2).tolist() for k in ('shoulder','upperArm','lowerArm','hand','thigh','calf','foot')})
