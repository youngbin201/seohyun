import sys,os; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),os.path.join(os.path.dirname(os.path.abspath(__file__)),'../lib')]
import numpy as np, cv2
from rast import render
S='../out/r/'
def concept():
    if not os.path.exists('../concept/concept.png'): print('concept.png is not here: the previews show a white page in its place'); return np.full((1408,704,3),255,np.uint8),np.zeros((1408,704),np.uint8)
    a=cv2.imread('../concept/concept.png',cv2.IMREAD_UNCHANGED).astype(float); al=a[...,3:]/255; return (a[...,:3]*al+255*(1-al)).astype(np.uint8),a[...,3]
# concept pixels -> cm: x=(px-CX)*K, y=(GY-py)*K
CX,GY,K=354.6,1375.,.1180
def crop(im,x0,x1,y0,y1,h):
    """concept window given in cm"""
    a,b,c,d=CX+x0/K,CX+x1/K,GY-y1/K,GY-y0/K; M=np.array([[(b-a)/ (h*(x1-x0)/(y1-y0)),0,a],[0,(d-c)/h,c]]); return cv2.warpAffine(im,M,(int(round(h*(x1-x0)/(y1-y0))),h),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderValue=(255,255,255))
def ortho(ms,x0,x1,y0,y1,h,az=0,el=0,**kw):
    w=int(round(h*(x1-x0)/(y1-y0))); c=((x0+x1)/2,(y0+y1)/2,0); im=render(ms,az,el,center=c,span=max(x1-x0,y1-y0) if w>h else (y1-y0),size=(w,h),**kw); return im
def bleed(im,mask,px,back):
    """charts run on over their border by px texels, everything else gets one plain colour"""
    from scipy.ndimage import distance_transform_edt as edt
    d,(j,i)=edt(~mask,return_indices=True); return np.where((d<=px)[...,None],im[j,i],np.asarray(back,float))
