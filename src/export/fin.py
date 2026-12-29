"""export: the pictures as they are handed over -> export/textures. The scalp takes the colour of the hair, a second face picture keeps the bare scalp for other hair styles"""
import cv2,numpy as np,shutil,os
A='../export/tex/'; Z='../../export/textures/'; os.makedirs(Z,exist_ok=True); png=[cv2.IMWRITE_PNG_COMPRESSION,9]
for f in os.listdir(A):
    if not f.startswith('face_'): shutil.copy(A+f,Z+f)
a=cv2.imread(A+'face_albedo.png').astype('f4'); o=cv2.imread(A+'face_orm.png'); m=o[...,0:1].astype('f4')/255; c=np.array([40,42,54],'f4')
cv2.imwrite(Z+'face_albedo.png',np.clip(a*(1-m)+c*m+.5,0,255).astype('u1'),png); cv2.imwrite(Z+'face_albedo_bare_scalp.png',a.astype('u1'),png); o[...,0]=0; cv2.imwrite(Z+'face_orm.png',o,png); shutil.copy(A+'face_normal.png',Z+'face_normal.png')
h=cv2.imread(Z+'hoodie_orm.png'); print('hoodie metal points (cord tips)',(h[...,0]>10).mean()); print(sorted(os.listdir(Z)),'scalp share',float(m.mean()))
cv2.imwrite('../out/x1/face_al.png',cv2.resize(np.hstack([cv2.imread(Z+'face_albedo.png'),cv2.imread(Z+'face_albedo_bare_scalp.png')]),(1400,700),interpolation=cv2.INTER_AREA))
