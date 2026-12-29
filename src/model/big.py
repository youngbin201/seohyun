"""the four times enlarged drawing in body centimetres"""
import cv2,numpy as np,functools
from draw_clean import K,GY,CX
@functools.lru_cache(1)
def img(): return cv2.imread('../concept/concept4.png')
def crop(cx,cy,span,size,I=None):
    """same framing as full.drawing(), sharp"""
    w,h=size; s=h/span; k=K/4; I=img() if I is None else I; M=np.float32([[1/(s*k),0,(CX+(cx-(w/2)/s)/K)*4+1.5],[0,1/(s*k),(GY-(cy+span/2)/K)*4+1.5]]); return cv2.warpAffine(I,M,size,flags=(cv2.INTER_AREA if s*k<.7 else cv2.INTER_CUBIC)|cv2.WARP_INVERSE_MAP,borderValue=(255,)*3 if I.ndim==3 else 0)
if __name__=='__main__':
    S='../out/r/'; I=img(); a=cv2.imread('../concept/concept.png'); d=np.abs(cv2.resize(I,(a.shape[1],a.shape[0]),interpolation=cv2.INTER_AREA).astype(float)-a); print(I.shape,'mean diff to the original',d.mean().round(2),'99.9%',np.percentile(d,99.9)); cv2.imwrite(S+'e_top.png',crop(0,152.5,18,(1500,1000))); cv2.imwrite(S+'e_face.png',crop(0,143,16,(1500,1100)))
