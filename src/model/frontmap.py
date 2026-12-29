"""what is seen from the front in the drawing's pose: part number, face and position per grid point (orthographic); outlines of the cloth there and in the drawing"""
from draw4 import *; import pickle,ao; from full import drawing_pose; from posing import skin_sleeve,skin
from draw_clean import K,GY,CX
def posed(m,R=None,P=None):
    if R is None: R,P=drawing_pose()
    a=skin_sleeve(m['V'],m['W'],R,P,0); b=skin(m['V'],m['W'],R,P,0); far=np.linalg.norm(m['V'][:,:2]-[0,120],axis=1)>22; lip=(m['part']==6)&(abs(m['V'][:,0])>20); return np.where(((m['part']<4)|lip)[:,None],a,b)
class First:
    """first hit along -z of a posed mesh"""
    def __init__(s,V,F): s.V,s.F=V,F; s.R=ao.Rays([dict(V=V,F=F)]); s.sc=s.R.sc
    def __call__(s,X,Y,z=60.):
        O=np.stack([X.ravel(),Y.ravel(),np.full(X.size,z)],1).astype(np.float32); D=np.tile(np.array([0,0,-1.],np.float32),(len(O),1)); f=s.sc.run(O,D); d=s.R.dist(O,D); return f.reshape(X.shape),(z-d).reshape(X.shape)
if __name__=='__main__':
    m=pickle.load(open('hoodmesh.pkl','rb')); V=posed(m); r=First(V,m['F']); h=.05; X,Y=np.meshgrid(np.arange(-32,32,h),np.arange(136,81,-h)); f,z=r(X,Y); f=np.asarray(f).astype(int); part=np.where(f>=0,m['part'][m['F'][np.maximum(f,0),0]],-1)
    I=img(); k=lambda x,y:(((CX+x/K)*4+1.5).astype(np.float32),((GY-y/K)*4+1.5).astype(np.float32)); a=cv2.remap(I,*k(X,Y),cv2.INTER_LINEAR); C=np.array([[200,200,200],[120,120,120],[120,200,120],[200,160,110],[110,160,240],[60,60,60],[90,90,200],[40,220,220],[40,220,220]],np.uint8); b=np.where(part[...,None]>=0,C[np.maximum(part,0)],255).astype(np.uint8)
    e=np.zeros(part.shape,bool); e[:,1:]|=part[:,1:]!=part[:,:-1]; e[1:]|=part[1:]!=part[:-1]; o=a.copy(); o[cv2.dilate(e.astype(np.uint8),np.ones((2,2)))>0]=(0,0,255); cv2.imwrite(S+'fm.png',np.vstack([np.hstack([o[:560],b[:560]]),np.hstack([o[560:1100],b[560:1100]])])); np.savez('../out/fm.npz',part=part,X=X,Y=Y)
