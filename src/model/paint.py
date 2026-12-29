"""skin colours of the face as a function of the place on the head (body cm); used for the preview and for the final texture"""
from sculpt import st
import numpy as np
c_=lambda *a:np.array(a,float)
SKIN,MID,BLUSH,SPOT,HATCH=c_(254,229,213),c_(253,216,199),c_(254,196,177),c_(250,200,186),c_(248,176,160)
HL=[(-6.45,141.95,-6.85,140.35),(-6.05,142.45,-6.5,140.15),(-5.6,142.65,-6.0,139.95),(-5.2,142.75,-5.5,139.85),(-4.8,142.85,-5.02,139.72),(-4.42,142.85,-4.55,139.62),(-4.02,142.8,-4.08,139.75),(-3.62,142.7,-3.62,139.98),(-3.25,142.6,-3.2,140.2),(-2.9,142.4,-2.92,140.5)] # hatch strokes on the cheeks: start and end
import os
_F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'facepaint.npz'); FP=np.load(_F)['C'].astype(np.float32) if os.path.exists(_F) else None; SKIN=c_(254,224,206)
def skin(P,N=None):
    """the front from the drawing (facepaint.py), running out into plain skin towards the ears"""
    from scipy.ndimage import map_coordinates
    x,y,z=np.asarray(P,float).T; a=np.abs(x); C=np.tile(SKIN,(len(x),1)); u=np.clip(a,0,7.9)*50-.5; v=np.clip(152-y,0,19.9)*50-.5; D=np.stack([map_coordinates(FP[...,k],[v,u],order=1,mode='nearest') for k in range(3)],1); w=st(.6,4.2,z)*st(136.4,138.,y)*st(147,145.5,y); phi=np.degrees(np.arctan2(a,z+1.)); w=w*(1-st(37.,60.,phi)); return C+(D-C)*w[:,None]   # the blush runs out round towards the ear, so it has no edge from the side
def hatch(P):
    """0..1 strength of the hatch strokes"""
    return np.zeros(len(P))   # the strokes are part of the picture now
    x,y,z=np.asarray(P,float).T; a=-abs(x); w=np.zeros(len(x))
    for x0,y0,x1,y1 in HL: t=np.clip((y0-y)/(y0-y1),0,1); xc=x0+(x1-x0)*t; h=.030+.035*np.sin(np.pi*np.clip(t,0,1))**.7; w=np.maximum(w,st(h+.035,h-.01,abs(a-xc))*st(0,.25,t)*st(1.,.72,t)*(y<=y0+.02)*(y>=y1-.02))
    return w*st(5.0,6.3,z)
