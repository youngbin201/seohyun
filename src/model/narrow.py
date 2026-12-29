"""narrower, softer shoulders as in the drawing: one smooth sideways warp for skin, clothes and joints (A-pose, cm)"""
import pickle,numpy as np
D=1.2
_Y=[60,80,88,96,104,111,114,118,122,126,130,150]; _A=[18.2,18.2,18.2,16.4,15.2,14.3,12.8,10.5,8.5,6.5,5.0,5.0]; _B=[22,22,22,21,19.5,18.6,18,17,15.5,13.5,12.5,12.5]
def warp(P,d=D):
    P=np.asarray(P,float); q=P.copy(); x=P[...,0]; a=np.abs(x); y=P[...,1]; lo=np.interp(y,_Y,_A); hi=np.interp(y,_Y,_B); t=np.clip((a-lo)/(hi-lo),0,1); t=t*t*(3-2*t); q[...,0]=x-np.sign(x)*d*t; return q
if __name__=='__main__':
    from mesh2 import normals,tris
    G=pickle.load(open('skin2.pkl','rb')); G['X']=warp(G['X']); pickle.dump(G,open('skin3.pkl','wb'))
    o=pickle.load(open('hoodie2.pkl','rb')); o['X2']=warp(o['X2']); o['N2']=normals(o['X2'],o['H']['F']); o['hood']['V']=warp(o['hood']['V']); o['lips']=[(k,l,[warp(r) for r in R]) for k,l,R in o['lips']]
    for c in o['cords'].values(): c['V']=warp(c['V']); c['c']=warp(c['c'])
    pickle.dump(o,open('hoodie3.pkl','wb'))
    b=pickle.load(open('bra_wide.pkl','rb')); b['V']=warp(b['V']); 
    for t in b['trims']+b.get('straps',[]): t['V']=warp(t['V'])
    pickle.dump(b,open('bra3.pkl','wb')); print('ok',{k:type(v).__name__ for k,v in b.items()})
