"""side by side with the concept in the same scale: concept | render | blend"""
from tools import *; import rast
con,_=concept(); K=.121;GY=1350.;CX=354.9
def cwin(cx,cy,span,w,h):
    s=h/span; M=np.float32([[1/(s*K),0,CX+(cx-(w/2)/s)/K],[0,1/(s*K),GY-(cy+span/2)/K]]); return cv2.warpAffine(con,M,(w,h),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderValue=(255,255,255))
def rgb(im): return im[...,::-1]
def cmp(ms,cx,cy,span,name,size=(900,1100),mode='clay',**k):
    w,h=size; a=rast.render(ms,0,0,center=(cx,cy,0),span=span,size=(w,h),mode=mode,bg=(1,1,1),**k); a=a[...,::-1] if mode!='flat' else a; a=a if a.dtype==np.uint8 else (np.clip(a,0,1)*255).astype(np.uint8)
    c=cwin(cx,cy,span,w,h); b=np.hstack([c,a,(c*.5+a*.5).astype(np.uint8)]); cv2.imwrite(S+name,b); return b
