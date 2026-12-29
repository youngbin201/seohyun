"""export: hands the unrolled hair sheet to the page that paints it. Run from model"""
import sys,json,pickle,numpy as np
sys.path[:0]=['.','../export']; from glb2 import tangents
P=pickle.load(open('../export/build/parts.pkl','rb')); m=P['M']['hair']; h=P['hair']; src,uv,T=h['src'].astype('<u4'),h['uv'],h['T'].astype('<u4'); V=m['V'][src]; N=m['N'][src]; N=N/np.linalg.norm(N,axis=1,keepdims=True)
tan=tangents(V,N,uv*[1,-1],T); tan[:,3]*=1   # the picture's green axis points up, v runs down
q=uv[T]; e,f=q[:,1]-q[:,0],q[:,2]-q[:,0]; A=e[:,0]*f[:,1]-e[:,1]*f[:,0]; print('sign of the basis',np.unique(np.sign(tan[:,3]),return_counts=True),'triangles',int((A>0).sum()),int((A<0).sum()))
b=bytearray(); J=dict(n=len(src),t=len(T),points=len(m['V']))
for k,a in(('src',src),('uv',uv.astype('<f4')),('tan',tan.astype('<f4')),('idx',T)): J[k]=len(b); b+=a.tobytes()
open('../export/build/bake/hair.bin','wb').write(b); json.dump(J,open('../export/build/bake/hair.json','w')); print(J)
