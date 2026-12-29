"""legs and feet taken from the drawing (the leg on the viewer's right, used for both sides because the skin sheet is mirrored); tex_skin.py asks for colours by place on the body"""
from tools import *; import numpy as np,cv2,os,functools; from scipy.ndimage import gaussian_filter,gaussian_filter1d,distance_transform_edt,map_coordinates; from big import img; from sculpt import st; from draw_clean import K,GY,CX
YTOP,YBOT,STEP=74.,-5.2,.05; X0,X1=-1.2,16.2; NT=256
_F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'legpaint.npz')
def px(x,y): return (CX+np.asarray(x,float)/K+.5)*4-.5,(GY-np.asarray(y,float)/K+.5)*4-.5
def picture():
    """the leg on a straight cm grid, background and outline replaced by the skin next to them; plus both edges per row"""
    a=img().astype(np.float32); w_=(a.min(2)>238).astype(np.uint8); _,lab=cv2.connectedComponents(w_,connectivity=4); ids=np.unique(np.r_[lab[0],lab[-1],lab[:,0],lab[:,-1]]); bg=np.isin(lab,ids[ids>0])
    yy=np.arange(YTOP,YBOT,-STEP); xx=np.arange(X0,X1,STEP); u,v=[c.astype(np.float32) for c in px(*np.meshgrid(xx,yy))]; f=lambda i:cv2.remap(i,u,v,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); I=f(cv2.GaussianBlur(a,(0,0),1.1))[...,::-1]; B=f(bg.astype(np.float32))>.5
    # this leg only: the piece connected to its middle
    skin=~B; _,l=cv2.connectedComponents(skin.astype(np.uint8),connectivity=4); me=l==l[len(yy)//2,int((6.8-X0)/STEP)]; L=np.array([xx[r].min() if r.any() else np.nan for r in me]); R=np.array([xx[r].max() if r.any() else np.nan for r in me]); i=np.arange(len(yy)); L,R=[np.interp(i,i[np.isfinite(c)],c[np.isfinite(c)]) for c in (L,R)]
    d=distance_transform_edt(me)*STEP; dark=I.max(2)<150; ok=(d>.24)&~(dark&(d<.5)); j=distance_transform_edt(~ok,return_distances=False,return_indices=True); return yy,xx,I[j[0],j[1]],L,R,ok
def make():
    yy,xx,I,L,R,ok=picture(); L1,R1=gaussian_filter1d(L,3),gaussian_filter1d(R,3); t=(np.arange(NT)+.5)/NT; ins=.62; X=(L1+ins)[:,None]+(R1-L1-2*ins)[:,None]*t; r=np.repeat(np.arange(len(yy))[:,None],NT,1); leg=np.stack([map_coordinates(I[...,k],[r,(X-X0)/STEP],order=1,mode='nearest') for k in range(3)],-1).clip(0,255)
    # the white strokes on thigh and shin are light, not skin: kept at half strength
    lo=cv2.GaussianBlur(leg.astype(np.float32),(0,0),24); hot=np.clip((leg.min(2)-lo.min(2)-10)/30,0,1); hot=cv2.GaussianBlur(hot.astype(np.float32),(0,0),1.2); base=leg.copy(); m=hot<.05; j=distance_transform_edt(~m,return_distances=False,return_indices=True); base=leg[j[0],j[1]]; base=cv2.GaussianBlur(base.astype(np.float32),(0,0),3)*(hot>.02)[...,None]+leg*(hot<=.02)[...,None]; leg=base+(leg-base)*.62
    np.savez_compressed(_F,yy=yy,xx=xx,leg=leg.round().astype(np.uint8),foot=I.clip(0,255).round().astype(np.uint8),L=L1,R=R1); cv2.imwrite('../out/r/legrect.png',np.hstack([cv2.resize(leg[...,::-1].astype(np.uint8),(700,1500)),cv2.resize(I[yy<10][...,::-1].clip(0,255).astype(np.uint8),(1500,1300)) if False else cv2.copyMakeBorder(cv2.resize(I[yy<10][...,::-1].clip(0,255).astype(np.uint8),(1500,int(1500*(yy<10).sum()/len(xx)))),0,1500-int(1500*(yy<10).sum()/len(xx)),0,0,cv2.BORDER_CONSTANT)])); print('rows',len(yy),'KB',os.path.getsize(_F)//1024)
if __name__=='__main__': make()
# ---- on the body: x outwards from the middle of the body, y up, z to the front (cm); sheet of the left leg
GAPS=np.array([5.0,6.3,7.5,8.75]); DRAWN=np.array([3.18,4.80,6.17,7.28])   # clefts between the toes: on the model, in the drawing
@functools.lru_cache(1)
def data():
    d=np.load(_F); return {k:d[k] for k in d.files}
def cut(V,E,ax,q):
    """points where the edges cross the plane coordinate[ax]=q"""
    a,b=V[E[:,0]],V[E[:,1]]; k=(a[:,ax]-q)*(b[:,ax]-q)<0; a,b=a[k],b[k]; t=(q-a[:,ax])/(b[:,ax]-a[:,ax]); return a+(b-a)*t[:,None]
def shape(V,F):
    """outlines of the model's leg from the front, of its foot from above, and the way along the top of the foot"""
    ok=(V[:,0]>-.01)&(V[:,1]<80)&(V[:,0]<19); T=F[ok[F].all(1)]; E=np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1),axis=0); yy=np.arange(1.,79,.5); a=np.array([(lambda p:[p[:,0].min(),p[:,0].max()])(cut(V,E,1,y)) for y in yy]); a=gaussian_filter1d(a,1.,axis=0)
    lo=(V[E]).max(1)[:,1]<10.; E2=E[lo]; zz=np.arange(-6,13.4,.4); b=np.array([(lambda p:[p[:,0].min(),p[:,0].max(),p[:,1].max()])(cut(V,E2,2,z)) for z in zz]); b[:,:2]=gaussian_filter1d(b[:,:2],1.,axis=0); k=zz>=2; top=np.minimum.accumulate(gaussian_filter1d(b[k,2],1.)); arc=np.r_[0,np.cumsum(np.hypot(np.diff(zz[k]),np.diff(top)))]; return dict(yy=yy,leg=a,zz=zz,foot=b[:,:2],za=zz[k],arc=arc)
def look(im,r,c): return np.stack([map_coordinates(im[...,k].astype(np.float32),[r,c],order=1,mode='nearest') for k in range(3)],1)
def legs(Q,N,S_,base):
    """colours for the legs and how far they count"""
    D=data(); x,y,z=Q.T; yr=lambda y:(YTOP-y)/STEP; bk=D['leg'].astype(np.float32)[:,60:196].mean(1); bk=gaussian_filter1d(bk,4/STEP,axis=0)
    l,r=[np.interp(y,S_['yy'],S_['leg'][:,k]) for k in (0,1)]; t=np.clip((x-l)/(r-l),0,1); front=look(D['leg'],yr(np.minimum(y,YTOP-.6)),t*(NT-1)); back=np.stack([np.interp(yr(np.clip(y,9,70)),np.arange(len(bk)),bk[:,k]) for k in range(3)],1); wf=st(-.30,.40,N[:,2]); C=back+(front-back)*wf[:,None]
    # top of the foot: the way from the ankle to the toes
    a=np.interp(z,S_['za'],S_['arc']); yd=9.-.93*a; fl,fr=[np.interp(z,S_['zz'],S_['foot'][:,k]) for k in (0,1)]; L,R=[np.interp(yd,D['yy'][::-1],D[k][::-1]) for k in 'LR']; s=np.clip((x-fl)/(fr-fl),0,1); x1=L+.35+(R-L-.7)*s; x2=np.interp(x,np.r_[2.6,GAPS,10.],np.r_[.62,DRAWN,8.9]); k=st(7.5,10.5,z); xd=x1+(x2-x1)*k; foot=look(D['foot'],yr(np.maximum(yd,-2.2)),(xd-X0)/STEP); tip=np.array([254,221,204.]); q=st(-1.4,-2.2,yd); foot=foot+(tip-foot)*q[:,None]
    side=np.array([249,206,189.]); up=st(.05,.45,N[:,1]+.35*N[:,2]); foot=side+(foot-side)*up[:,None]; w=st(9.6,8.4,y)*st(-1.,3.,z); C=C+(foot-C)*w[:,None]
    low=st(9.5,7.,y)*st(3.,-1.,z); C=C+(np.array([249,208,191.])-C)*low[:,None]; return base+(C-base)*st(76.,69.,y)[:,None]
def toe_lines(Q,N):
    """clefts between the toes: 0..1"""
    x,y,z=Q.T; o=np.zeros(len(Q))
    for i,g in enumerate(GAPS):
        z1=(13.3,13.35,12.8,12.1)[i]; z0=z1-(2.7,3.0,3.3,3.0)[i]; g_=g+.10*(z1-z)*(i-1.2)*-.35; u=np.clip((z-z0)/(z1-z0),0,1); w=.055+.045*u; o=np.maximum(o,np.exp(-((x-g_)/w)**2)*st(z0,z0+1.4,z)*st(z1+.8,z1+.3,z)*(y<4.5)*(N[:,1]>-.35))
    return o
