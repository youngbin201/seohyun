"""quads of the face as lines, for judging the flow of the mesh"""
import pickle,numpy as np,cv2,sys
from mesh2 import *
def wire(X,Q,az=0,el=0,c=(0,143,3),span=26,size=(900,900),sel=None,N=None):
    a,e=np.radians(az),np.radians(el); Ry=np.array([[np.cos(a),0,-np.sin(a)],[0,1,0],[np.sin(a),0,np.cos(a)]]); Rx=np.array([[1,0,0],[0,np.cos(e),-np.sin(e)],[0,np.sin(e),np.cos(e)]]); R=Rx@Ry
    p=(X-np.array(c))@R.T; k=size[1]/span; P=np.stack([size[0]/2+p[:,0]*k,size[1]/2-p[:,1]*k],1); im=np.full((size[1],size[0],3),255,np.uint8); T=Q[:,3]<0; q4=np.where(T[:,None],Q[:,[0,1,2,2]],Q)
    n=np.cross(p[q4[:,2]]-p[q4[:,0]],p[q4[:,3]]-p[q4[:,1]]); z=p[q4].mean(1)[:,2]; o=np.argsort(z)
    for f in o:
        if n[f,2]<=0: continue
        if sel is not None and not sel[f]: continue
        poly=np.round(P[q4[f]]*8).astype(np.int32); s=np.clip(n[f,2]/np.linalg.norm(n[f]),0,1); g=int(150+95*s); cv2.fillPoly(im,[poly],(g,g,g),cv2.LINE_AA,3); cv2.polylines(im,[poly],True,(70,50,60),1,cv2.LINE_AA,3)
    return im
if __name__=='__main__':
    S='../out/r9/'; D=pickle.load(open('fig3.pkl','rb')); X,Q=D['X'],D['Q']; k=(X[Q.clip(0)][:,:,1].mean(1)>132)
    cv2.imwrite(S+'w0.png',np.hstack([wire(X,Q,a,0,sel=k) for a in (0,45,90)]))
