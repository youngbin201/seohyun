"""export: finishes the painted hair sheet: edges bled outwards, saved as PNG. Run from model"""
import cv2,numpy as np,sys,os
from scipy.ndimage import distance_transform_edt as edt
n=4096; B='../export/build/bake/'; O='../export/tex/'
def rd(k): return np.fromfile(B+f'hair{k}.raw',np.uint8).reshape(n,n,4)
a=[rd(k) for k in range(3)]; m=a[0][...,3]>127; print('covered',round(m.mean(),3)); d,(j,i)=edt(~m,return_indices=True)
base=np.array([54,42,40],np.uint8)   # plain hair colour between the strips
def fin(k,back,bl=10): x=a[k][...,:3]; y=x[j,i]; y[d>bl]=back; return y
alb=fin(0,base); nrm=fin(1,(128,128,255)); orm=fin(2,(255,150,0))
half=lambda x:cv2.resize(x,(n//2,n//2),interpolation=cv2.INTER_AREA)
h=half(nrm).astype(float)/127.5-1; h/=np.linalg.norm(h,axis=-1,keepdims=True); 
for f,x in(('hair_albedo',alb),('hair_normal',np.clip(np.round(h*127.5+127.5),0,255).astype(np.uint8)),('hair_orm',half(orm))): cv2.imwrite(O+f+'.png',x[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,7]); print(f,x.shape,os.path.getsize(O+f+'.png')//1024,'KB')
print('albedo mean',alb[m].mean(0).round(1),'normal mean',nrm[m].mean(0).round(1),'orm mean',orm[m].mean(0).round(1))
S='../out/b2/'; cv2.imwrite(S+'hs.png',np.hstack([cv2.resize(x[...,::-1],(900,900),interpolation=cv2.INTER_AREA) for x in(alb,nrm,orm)]))
