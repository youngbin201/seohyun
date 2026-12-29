"""coarse cage of the neck with numbers, to see where a regular neck can be joined"""
from wirelook import *; import pickle
from bodyC import base
from mesh2 import normals
S='../out/r9/'
B=base(); Q=B['Q']; n=len(B['P']); X=pickle.load(open('skin3c.pkl','rb'))['X'][:n]; np.savez('cage0.npz',Q=Q,P=B['P'],m=B['mir']); H=pickle.load(open('h2.pkl','rb'))['H']; print(n,len(Q),'tri',(Q[:,3]<0).sum())
inv=np.full(n,-1); inv[H.u]=np.arange(len(H.u))
def lab(az,el,c,span,size,ylo=122,yhi=146):
    k=(X[np.maximum(Q,0)][:,:,1].max(1)<yhi)&(X[np.maximum(Q,0)][:,:,1].min(1)>ylo); im=wire(X,Q[k],az,el,c=c,span=span,size=size); a,e=np.radians(az),np.radians(el); Ry=np.array([[np.cos(a),0,-np.sin(a)],[0,1,0],[np.sin(a),0,np.cos(a)]]); Rx=np.array([[1,0,0],[0,np.cos(e),-np.sin(e)],[0,np.sin(e),np.cos(e)]]); R=Rx@Ry; p=(X-np.array(c))@R.T; s=size[1]/span; U=np.stack([size[0]/2+p[:,0]*s,size[1]/2-p[:,1]*s],1); F=np.concatenate([Q[k][:,[0,1,2]],Q[k][Q[k][:,3]>=0][:,[0,2,3]]]); N=normals(X,F)@R.T; vis=np.unique(F)
    for i in vis:
        if N[i,2]>.1 and X[i,0]>=-1e-6 and 0<U[i,0]<size[0] and 0<U[i,1]<size[1]: cv2.putText(im,(str(inv[i]) if inv[i]>=0 else 'b%d'%i),(int(U[i,0])+2,int(U[i,1])-2),0,.40,(0,0,220) if inv[i]>=0 else (160,60,0),1,cv2.LINE_AA)
    return im
cv2.imwrite(S+'neck0.png',np.hstack([lab(90,0,(3,135,0),19,(1250,1250)),lab(25,0,(3,133,0),17,(1250,1250))]))
