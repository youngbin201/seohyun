"""the drawing's hoodie without hair, cords, skin and outline: separate clean cloth pictures for torso, both sleeves and hood"""
from tools import *; from scipy.ndimage import gaussian_filter, binary_erosion, binary_dilation, label
K,GY,CX=.121,1350.,354.9; UP=3
px=lambda P:np.array([[CX+x/K,GY-y/K] for x,y in P],np.float32)
def poly(P,shape): m=np.zeros(shape,np.uint8); cv2.fillPoly(m,[np.round(px(P)*16).astype(np.int32)],1,cv2.LINE_8,4); return m>0
def region():
    from mask import bgmask
    con,A=bgmask(); c=con.astype(float); sat=c.max(2)-c.min(2); v=c.mean(2); h,w=v.shape; Y,X=np.mgrid[0:h,0:w]; x=(X-CX)*K; y=(GY-Y)*K; g=A&(sat<20)&(v>52)&(y>82.6)&(y<134.3); lab,n=label(g); k=np.bincount(lab.ravel()); k[0]=0; return con,c,sat,v,x,y,A,lab==k.argmax()
# side lines of the torso in the drawing: y, left x, right x, middle
SIDE=np.array([(82.0,-17.2,15.2,-1.0),(87.0,-16.9,14.95,-.95),(88.0,-17.3,15.2,-.9),(90,-17.9,16.1,-.85),(92,-17.6,16.1,-.8),(93.3,-17.1,15.8,-.75),(95,-16.4,15.2,-.7),(98,-15.3,14.5,-.6),(101,-15.1,14.2,-.5),(105,-14.95,14.05,-.42),(110,-14.8,14.05,-.33),(115,-14.6,14.1,-.22),(120,-14.45,14.2,0),(124,-14.45,14.4,0),(127.5,-14.2,14.2,0),(134,-14.2,14.2,0)])
OUTL=[(-15.2,127.0),(-17.3,123.4),(-18.9,119.6),(-20.5,116),(-22.0,112.6),(-23.5,109.1),(-24.8,105.8),(-25.9,102.7),(-26.9,99.7),(-27.9,97.0),(-29.2,94.3),(-28.6,92.2),(-28.2,91.4),(-30.6,91.2),(-31.0,90.0),(-30.6,88.7),(-29.9,88.3),(-29.8,88.1),(-30.2,87.6),(-30.9,86.7),(-31.3,86.0)]
INL=[(-14.7,112.5),(-14.8,108),(-14.9,105.3),(-15.0,102.7),(-15.1,100.2),(-15.4,97.6),(-16.1,95.4),(-17.0,93.6),(-17.5,92.8),(-17.8,92.4),(-18.1,92.0),(-18.5,91.4),(-18.7,91.2),(-19.0,90.6),(-20.2,88.6),(-21.8,86.6),(-22.8,86.0),(-23.0,85.8),(-24.3,84.7),(-25.2,83.7),(-26.0,82.9)]
OUTR=[(14.9,126.6),(16.0,123.6),(17.6,120.0),(19.2,116.4),(20.9,112.6),(22.5,109),(23.9,105.7),(25.2,102.8),(26.6,100.4),(27.9,97.5),(28.6,94.9),(27.6,92.2),(27.3,91.6),(29.6,91.3),(30.6,90.3),(29.9,88.7),(29.4,87.9),(29.4,87.7),(29.9,87.2),(30.6,86.4),(31.1,85.7)]
INR=[(14.2,112.5),(14.15,108),(14.1,105.3),(14.1,102.7),(14.2,100.2),(14.5,97.6),(15.1,95.4),(15.8,93.2),(16.2,92.4),(16.6,92.0),(17.0,91.6),(17.6,90.6),(17.8,90.2),(18.2,89.6),(19.6,88.0),(21.4,86.8),(22.4,86.3),(22.7,86.1),(23.6,85.0),(24.6,83.9),(25.8,82.7)]
CORD=[[(-6.35,126.2),(-4.9,126.2),(-4.15,122.5),(-4.1,112.9),(-4.2,110.4),(-5.25,110.4),(-5.6,113),(-6.1,118),(-6.2,122)],[(4.75,122),(4.6,126.6),(6.7,126.8),(6.6,121),(6.45,116),(6.1,114.0),(5.1,114.0),(4.75,117)]]
def torso_poly(): return [(l,y) for y,l,r,m in SIDE]+[(r,y) for y,l,r,m in SIDE[::-1]]
def fill(img,m,sig=(1,2,4,8,16,40)):
    """push-pull: known pixels stay, unknown ones get a smooth continuation"""
    a=img*m[...,None]; w=m.astype(float); out=a.copy(); have=w.copy()
    for s in sig:
        n=np.stack([gaussian_filter(out[...,k]*have,s) for k in range(img.shape[2])],-1); d=gaussian_filter(have,s); q=n/np.maximum(d,1e-6)[...,None]; new=(have<.5)&(d>.08 if s<40 else d>1e-5); out[new]=q[new]; have=np.where(new,1.,have)
    # soften the filled part
    f=np.stack([gaussian_filter(out[...,k],2.2) for k in range(img.shape[2])],-1); e=gaussian_filter((~m).astype(float),1.5)[...,None]; return np.where(m[...,None],out,out*(1-e)+f*e)
def layers():
    con,c,sat,v,x,y,A,g=region(); sh=v.shape; g=binary_erosion(g,iterations=1); cord=np.zeros(sh,bool)
    for q in CORD: cord|=poly(q,sh)
    hair=binary_dilation(~g&(y>118)&(abs(x)<12)&(abs(x)>4.4),iterations=2)|poly([(-10.9,134),(-10.9,121.5),(-9.6,119.4),(-5.4,119.2),(-5.6,121.2),(-6.9,124),(-6.2,134)],sh)|poly([(10.6,134),(10.5,121.5),(9.3,119.3),(5.2,119.2),(6.0,121.5),(6.0,134)],sh); base=g&~cord&~hair; in_=binary_erosion(A,iterations=3); base&=in_
    T=poly(torso_poly(),sh); L=poly(OUTL+INL[::-1],sh); R=poly(OUTR+INR[::-1],sh); edge=lambda M,n:binary_erosion(M,iterations=n); H=poly([(-14.4,128.2),(-13.4,131.3),(-12.4,133.2),(-11,134.2),(-6,134.2),(-6.5,128),(-9.5,127.3)],sh)|poly([(13.7,128.6),(13.1,131.2),(12.3,132.9),(10.4,134.2),(6,134.2),(6.5,128),(9.3,127.2)],sh)
    hoodline=poly([(-14.8,127.3),(-10.5,127.0),(-6.6,126.0),(-4,123.6),(0,119.7),(4,123.6),(6.6,126.0),(10.5,127.0),(14.8,127.3),(14.8,136),(-14.8,136)],sh)
    o={}
    for n,M in (('torso',edge(T,3)&base&~hoodline&(y>83.2)),('sleeveL',edge(L,2)&base),('sleeveR',edge(R,2)&base),('hood',edge(H,2)&g&~hair&(v>95))): o[n]=(fill(c,M),M)
    return o,(x,y)
if __name__=='__main__':
    o,(x,y)=layers(); a,b,r0,r1=57,652,226,680; ims=[]
    for n,(im,M) in o.items(): q=np.clip(im,0,255).astype(np.uint8).copy(); q[~M]=(q[~M]*.9+np.array([60,0,40])*.4).clip(0,255).astype(np.uint8); ims.append(cv2.resize(q[r0:r1,a:b],None,fx=1.7,fy=1.7,interpolation=cv2.INTER_CUBIC))
    cv2.imwrite(S+'cl1.png',np.vstack([np.hstack(ims[:2]),np.hstack(ims[2:])]))
