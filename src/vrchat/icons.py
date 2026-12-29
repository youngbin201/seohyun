"""VRChat: menu icons 256x256 from the pictures of look.cjs, and two drawn ones. Run from ../model"""
import cv2,glob,numpy as np
D='../vrchat/unity/Icons/'
for f in glob.glob(D+'*.png'):
    i=cv2.imread(f,-1)
    if i.shape[0]<=256: continue
    a=i[...,3:].astype('f4')/255; p=np.concatenate([i[...,:3]*a,a*255],2)
    if '/Face_' not in f: y,x=np.where(a[...,0]>.05); s=max(np.ptp(y),np.ptp(x))/2+10; cy,cx=(y.min()+y.max())/2,(x.min()+x.max())/2; M=np.array([[1,0,s-cx],[0,1,s-cy]],'f4'); p=cv2.warpAffine(p,M,(int(2*s),int(2*s)))
    p=cv2.resize(p,(256,256),interpolation=cv2.INTER_AREA); a=p[...,3:]/255; o=np.concatenate([p[...,:3]/np.maximum(a,1e-3),p[...,3:]],2); cv2.imwrite(f,np.clip(o,0,255).astype(np.uint8))
def draw(n,fn):
    m=np.zeros((1024,1024),np.uint8); fn(m); e=cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(45,45))); c=np.zeros((1024,1024,4),'f4'); c[e>0]=(70,58,62,255); c[m>0]=(250,246,248,255); c=cv2.resize(c,(256,256),interpolation=cv2.INTER_AREA); a=c[...,3:]/255; c[...,:3]/=np.maximum(a,1e-3); cv2.imwrite(D+n+'.png',np.clip(c,0,255).astype(np.uint8))
def dots(m): [cv2.circle(m,(x,512),88,255,-1) for x in(230,512,794)]
def hand(m):      # two fingers up
    cv2.ellipse(m,(520,690),(215,200),0,0,360,255,-1); L=lambda a,b,w:cv2.line(m,a,b,255,w,cv2.LINE_AA); L((440,640),(350,210),120); L((590,630),(690,210),120); L((330,700),(300,600),100)
draw('Face_More',dots); draw('Gesture',hand)
