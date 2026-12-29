"""the web of flesh between chest and upper arm (cm, A-pose): the breast muscle runs on into the arm as the front wall of the arm pit, the back muscle closes it behind.
Without it the arm looks plugged into a flat board and the pit is cut far too high"""
from fig2 import *
from scipy.spatial import cKDTree
PIT=dict(drop=3.0,c=(10.9,121.6,.2),r=(3.4,3.0,4.6),front=1.35,back=.5,ell=1.5,it=3)
def web(X,Q,m,wa,p=PIT):
    s=np.where(X[:,0]>=0,1,-1.); f=lambda P:P*np.c_[s,s*s,s*s]; P=f(X); F=tris(X,Q); c,r=np.array(p['c']),np.array(p['r'])
    e=np.linalg.norm((P-c)/r,axis=1); w=st(1.15,.25,e); N=f(normals(X,F)); down=st(.55,-.35,N[:,1])                 # the vault looks down, the front and back wall look forwards and backwards
    Y=P.copy(); Y[:,1]-=p['drop']*w*(.35+.65*down)
    # front wall: from the chest to the arm in one sheet; back wall a little fuller
    g=np.exp(-((P[:,0]-10.6)/2.3)**2)*st(117.6,120.6,P[:,1])*st(127.5,123.5,P[:,1]); Y[:,2]+=p['front']*g*st(-.6,1.0,P[:,2])*st(-.2,.5,N[:,2]); Y[:,2]-=p['back']*g*st(-1.,-3.,P[:,2])*st(.2,-.5,N[:,2])
    Z=f(Y); near=st(1.75,.7,np.linalg.norm((P-c+[0,1.,0])/(r*[1.25,1.35,1.2]),axis=1))
    for _ in range(p['it']): Z=fair(Z,F,p['ell']*near)
    return .5*(Z+Z[m]*[-1,1,1])
