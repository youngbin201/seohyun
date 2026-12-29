"""draw cords of the hoodie after the drawing: left and right edge by height, a top that dives into the eyelet, a slim metal tip"""
import numpy as np
from scipy.interpolate import PchipInterpolator as PC
from scipy.ndimage import gaussian_filter1d as gf
# (height, left edge, right edge) in cm as drawn; -1 = the cord on the left of the picture
EDGE={-1:[(125.42,-5.62,-5.50),(125.2,-5.66,-5.20),(124.8,-5.67,-4.98),(124.3,-5.69,-4.79),(123.8,-5.78,-4.70),(123.,-5.90,-4.75),(122.,-5.95,-4.86),(120.,-5.96,-4.90),(118.,-5.93,-4.85),(116.5,-5.83,-4.66),(115.,-5.68,-4.55),(114.,-5.52,-4.50),(113.3,-5.32,-4.46),(112.85,-5.06,-4.45)],
      1:[(126.0,5.93,6.05),(125.6,5.66,6.06),(125.1,5.44,6.06),(124.,5.35,6.07),(122.5,5.32,6.13),(121.,5.28,6.19),(119.,5.22,6.20),(117.6,5.16,6.15),(116.9,5.24,6.07),(116.4,5.35,5.95),(116.02,5.46,5.76)]}
TIP={-1:((-4.80,112.9),(-4.50,110.95),.150),1:((5.61,116.06),(5.58,114.5),.145)}
STROKES={-1:[([(-5.24,122.7),(-5.40,120.9),(-5.70,118.6)],.065),([(-5.36,123.92),(-5.12,124.16)],.06)],1:[([(5.65,121.3),(5.74,120.2),(5.85,119.05)],.065)]}   # folds drawn on the cords
NC,NR=26,30      # rings of the cloth part, rings with the metal tip
def lay(sg,front,th=.13):
    """front(points xy) -> height of the cloth below. returns the same record as hoodC.cord"""
    e=np.array(EDGE[sg]); y0,y1=e[0,0],e[-1,0]; u=np.linspace(0,1,NC); y=y0+(y1-y0)*(.55*u+.45*(u-np.sin(2*np.pi*u)/(2*np.pi))); l=PC(e[::-1,0],e[::-1,1])(y); r=PC(e[::-1,0],e[::-1,2])(y); a,b,w=TIP[sg]; a,b=np.array(a),np.array(b); q=np.array([0,.04,.96,1.])[:,None]
    x=np.r_[(l+r)/2,(a+(b-a)*q)[:,0]]; y=np.r_[y,(a+(b-a)*q)[:,1]]; hw=np.r_[(r-l)/2,[w,w,w*.92,w*.55]]; t=np.r_[np.full(NC,th),[w,w,w*.92,w*.55]]
    z=np.maximum.reduce([front(np.c_[x+o,y]) for o in (-hw,0*hw,hw)])+th+.10; k=np.argmax(z); f=z.copy()
    for i in range(k,len(z)): f[i]=max(z[i],z[k]-.06*(y[k]-y[i]))      # below the fullest place the cord hangs free
    z=np.maximum(gf(f,2.,mode='nearest'),z); z=z-np.interp(y0-y,[0,.45,1.3],[.42,.10,0]); c=np.c_[x,y,z]; T=np.gradient(c,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); A=np.array([1.,0,0])-T*T[:,:1]; A/=np.linalg.norm(A,axis=1,keepdims=True); G=np.cross(A,T); G*=np.sign(G[:,2:3])
    pr=[(-1,0),(-.72,.9),(.72,.9),(1,0),(.72,-.9),(-.72,-.9)]; X=np.stack([c+A*(hw*p)[:,None]*np.where(np.arange(NR)<NC,1/np.maximum(abs(A[:,0]),.8),1.)[:,None]+G*(t*o)[:,None] for p,o in pr],1); I=np.arange(NR*6).reshape(NR,6); J=np.roll(I,-1,1); Q=np.stack([I[:-1],J[:-1],J[1:],I[1:]],-1).reshape(-1,4); cap=[[I[-1,3],I[-1,4],I[-1,5],I[-1,0]],[I[-1,1],I[-1,2],I[-1,3],I[-1,0]]]
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; return dict(V=X.reshape(-1,3),Q=np.r_[Q,cap],c=c,s=s,tip=np.repeat(np.arange(NR)>=NC,6))
def remake(o):
    """replaces the first, plain cords of the cage model"""
    old=o['cords']; o['cords']={sg:lay(sg,(lambda c:lambda p:np.interp(-p[:,1],-c[:,1],c[:,2])-.24)(np.asarray(old[sg]['c']))) for sg in (-1,1)}; return o
