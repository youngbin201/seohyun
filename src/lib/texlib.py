"""UV-space rasteriser, edge padding and procedural noise for the texture bakes."""
import numpy as np,numba as nb,cv2
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter
@nb.njit(cache=True,fastmath=True)
def _uvr(P,T,A,W,H,out,mask):
    k=A.shape[1]
    for t in range(len(T)):
        a,b,c=T[t]; x0,y0=P[a]; x1,y1=P[b]; x2,y2=P[c]; D=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(D)<1e-12: continue
        i0=max(0,int(np.floor(min(x0,x1,x2)-1))); i1=min(W-1,int(np.ceil(max(x0,x1,x2)+1))); j0=max(0,int(np.floor(min(y0,y1,y2)-1))); j1=min(H-1,int(np.ceil(max(y0,y1,y2)+1)))
        for j in range(j0,j1+1):
            for i in range(i0,i1+1):
                px=i+.5; py=j+.5; w0=((x1-px)*(y2-py)-(x2-px)*(y1-py))/D; w1=((x2-px)*(y0-py)-(x0-px)*(y2-py))/D; w2=1-w0-w1; m=min(w0,w1,w2)
                if m<-1e-4: continue
                for q in range(k): out[j,i,q]=w0*A[a,q]+w1*A[b,q]+w2*A[c,q]
                mask[j,i]=1
def uvraster(uv,T,A,W,H):
    """uv has its origin bottom-left; images are top-down"""
    P=np.stack([uv[:,0]*W,(1-uv[:,1])*H],1); A=np.asarray(A,float); out=np.zeros((H,W,A.shape[1])); m=np.zeros((H,W),np.uint8); _uvr(P,T.astype(np.int64),A,W,H,out,m); return out,m>0
def pad(im,mask,px=24):
    d,(j,i)=edt(~mask,return_indices=True); r=im[j,i]; return np.where((d<=px)[...,None] if im.ndim==3 else d<=px,r,im)
@nb.njit(cache=True,parallel=True,fastmath=True)
def _vn(P,seed):
    n=len(P); r=np.empty(n)
    def h(a,b,c):
        x=(a*374761393+b*668265263+c*2147483647+seed*1274126177)&0xffffffff; x=((x^(x>>13))*1274126177)&0xffffffff; return ((x^(x>>16))&0xffff)/65535.
    for i in nb.prange(n):
        x,y,z=P[i]; a=int(np.floor(x)); b=int(np.floor(y)); c=int(np.floor(z)); u=x-a; v=y-b; w=z-c; u=u*u*(3-2*u); v=v*v*(3-2*v); w=w*w*(3-2*w)
        r[i]=((h(a,b,c)*(1-u)+h(a+1,b,c)*u)*(1-v)+(h(a,b+1,c)*(1-u)+h(a+1,b+1,c)*u)*v)*(1-w)+((h(a,b,c+1)*(1-u)+h(a+1,b,c+1)*u)*(1-v)+(h(a,b+1,c+1)*(1-u)+h(a+1,b+1,c+1)*u)*v)*w
    return r
def noise(P,s,seed=0,oct=1):
    """value noise in -1..1, s = feature size"""
    P=np.asarray(P,float); q=P.reshape(-1,P.shape[-1]); q=np.c_[q,np.zeros((len(q),3-q.shape[1]))] if q.shape[1]<3 else q; r=0; a=1; t=0
    for o in range(oct): r=r+a*(_vn(np.ascontiguousarray(q/s*2**o+17.3*o),seed+o)*2-1); t+=a; a*=.5
    return (r/t).reshape(P.shape[:-1])
def height_to_normal(h,sx,sy,mask=None):
    """h in cm, sx/sy: texels per cm -> tangent space normal (glTF: +Y up)"""
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))/2*sx; gy=-(np.roll(h,-1,0)-np.roll(h,1,0))/2*sy
    if mask is not None:
        m=mask&np.roll(mask,1,0)&np.roll(mask,-1,0)&np.roll(mask,1,1)&np.roll(mask,-1,1); gx=gx*m; gy=gy*m
    n=np.stack([-gx,-gy,np.ones_like(h)],-1); return n/np.linalg.norm(n,axis=-1,keepdims=True)
def save(p,a,q=92,full=False):
    """full: 4:4:4 chroma, needed for normal maps"""
    a=np.clip(a,0,1); im=(a*255+.5).astype(np.uint8); im=np.dstack([im]*3) if im.ndim==2 else im
    o=[cv2.IMWRITE_JPEG_QUALITY,q,cv2.IMWRITE_JPEG_OPTIMIZE,1]+([cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444] if full else []); cv2.imwrite(p,im[...,::-1] if im.shape[2]==3 else im[...,[2,1,0,3]],o if p.endswith('jpg') else [])
def smooth01(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def segd(P,a,b):
    a=np.asarray(a,float); b=np.asarray(b,float); ab=b-a; t=np.clip(((P-a)@ab)/(ab@ab+1e-12),0,1); return np.linalg.norm(P-a-t[...,None]*ab,axis=-1),t
