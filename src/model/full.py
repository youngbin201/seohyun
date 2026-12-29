"""everything together: head, hair, body, hoodie, shorts in the pose of the drawing; coloured previews and comparison with the drawing"""
from tools import *; import rast,pickle,sys; from rast import sheet; import numpy as np
from sculpt import st,rotz,rotx,roty; from mesh2 import tris,normals
from body import BONES,SKEL; import helpers; from posing import skin; from retarget import J0,fk,PAR
K,GY,CX=.121,1350.,354.9
def turn(ax,a):
    """rotation about a unit axis (right hand rule, degrees)"""
    ax=np.asarray(ax,float); ax=ax/np.linalg.norm(ax); a=np.radians(a); K_=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+np.sin(a)*K_+(1-np.cos(a))*(K_@K_)
ARM=dict(up=(18.,-12.),fore=(24.2,29.),hand=(68.4,35.8,-6.1))   # angle from the vertical and turn towards the viewer; for the hand also how far its back shows
FING=dict(index=(6.7,2.1,8.1),middle=(-2.1,-2.,9.9),ring=(-1.9,16.4,15.8),pinky=(.5,28.,60.)); THUMB=(42.4,5.5,-1.9,5.6)   # spread, bend at the knuckle, bend at the middle joint (solved from the drawn fingertips)
def drawing_pose(clav=1.5,hip=0.):
    """the pose of the drawing: arms a little off the body and slightly bent, hands stretched outwards with the palms down, fingers fanned downwards, thumbs down"""
    from retarget import between,spread_twist
    R={b:np.eye(3)[None] for b in BONES}; un=lambda v:np.asarray(v,float)/np.linalg.norm(v); J=J0; X={}
    def dirv(a,p): a,p=np.radians(a),np.radians(p); return np.array([np.sin(a)*np.cos(p),-np.cos(a)*np.cos(p),np.sin(p)])
    X['shoulder']=rotz(np.radians(-clav)); X['upperArm']=X['shoulder']@between(un(J['lowerArmL']-J['upperArmL']),X['shoulder'].T@dirv(*ARM['up'])); X['lowerArm']=X['upperArm']@between(un(J['handL']-J['lowerArmL']),X['upperArm'].T@dirv(*ARM['fore']))
    f0=un(J['middle1L']-J['handL']); s0=J['index1L']-J['pinky1L']; s0=un(s0-s0@f0*f0); b0=un(np.cross(s0,f0)); fr=lambda h,b:(lambda b_:np.stack([h,np.cross(h,b_),b_],1))(un(b-b@h*h)); h=dirv(*ARM['hand'][:2]); H=X['hand']=fr(h,np.array([0,1,np.tan(np.radians(ARM['hand'][2]))]))@fr(f0,b0).T
    for k,(sp,c1,c2) in FING.items():
        v=un(J[k+'2L']-J[k+'1L']); a=un(np.cross(b0,v)); a=a if (turn(a,30)@v)@b0<0 else -a
        for q,c in enumerate((c1,c1+c2,c1+1.6*c2)): X[f'{k}{q+1}']=H@turn(b0,sp)@turn(a,c)
    a=un(np.cross(un(J['thumb2L']-J['thumb1L']),f0)); A=H@turn(f0,THUMB[0])@turn(b0,THUMB[1])@turn(s0,THUMB[3]); X['thumb1']=A; X['thumb2']=A@turn(a,THUMB[2]); X['thumb3']=A@turn(a,THUMB[2]*1.7); M=np.diag([-1.,1,1])
    for b,m in X.items(): R[b+'L']=m[None]; R[b+'R']=(M@m@M)[None]
    spread_twist(R); P=fk(R,J['hips'][None]); R={k:v for k,v in R.items() if not k.startswith('_')}; helpers.rotations(R); return R,P
CO=dict(skin=np.array([254,226,208.])/255,hoodie=np.array([150,147,146.])/255,lining=np.array([62,64,66.])/255,shorts=np.array([62,57,59.])/255,white=np.array([222,220,222.])/255,cord=np.array([172,168,168.])/255)
def garment(name,R,P,cw,col,tcol):
    g=pickle.load(open(name+'.pkl','rb')); o=[]; V=skin(g['V'],cw[name]['W'],R,P,0); o.append(dict(V=V,F=g['F'],N=normals(V,g['F']),color=col,cloth=1))
    for t,w in zip(g['trims'],cw[name]['trims']): V=skin(t['V'],w,R,P,0); f=tris(V,t['Q']); o.append(dict(V=V,F=f,N=normals(V,f),color=tcol(t),cloth=1))
    for t,w in zip(g.get('straps',[]),cw[name]['straps']): V=skin(t['V'],w,R,P,0); f=tris(V,t['Q']); o.append(dict(V=V,F=f,N=normals(V,f),color=tcol(t),cloth=1))
    return o
def hoodie(R,P,cw):
    o=pickle.load(open('hoodie3.pkl','rb')); n1=o['n1']; H=o['H']; M2=H['M2']; W2=np.asarray(M2@cw['shell']); W2/=W2.sum(1,keepdims=True); out=[]; V=skin(o['X2'],W2,R,P,0); out.append(dict(V=V,F=H['F'],N=normals(V,H['F']),color=CO['hoodie'],name='shell'))
    h=o['hood']; V=skin(h['V'],cw['hood'],R,P,0); f=tris(V,h['Q']); N=normals(V,f); a=np.arange(h['n']); b=a+(h['m']-1)*h['n']; e=N[a]+N[b]; e/=np.linalg.norm(e,axis=1,keepdims=True); N[a]=e; N[b]=e; j=np.tile(np.arange(h['n']),h['m']); out.append(dict(V=V,F=f,N=N,color=np.where(j[:,None]>14.5,CO['lining'],CO['hoodie']),name='hood'))
    for k,l,Rr in o['lips']:
        Pp=[o['X2'][l]]+Rr; m=len(l); V=np.concatenate(Pp); W=np.tile(W2[l],(len(Pp),1)); V=skin(V,W,R,P,0); I=np.arange(len(V)).reshape(len(Pp),m); J=np.roll(I,-1,1); Q=np.stack([I[:-1],I[1:],J[1:],J[:-1]],-1).reshape(-1,4); f=tris(V,Q); nn=normals(V,f); mid=V.mean(0)
        if (nn[2*m:3*m]*(V[2*m:3*m]-mid)).sum()>0: Q=Q[:,::-1]; f=tris(V,Q); nn=normals(V,f)
        out.append(dict(V=V,F=f,N=nn,color=CO['hoodie']*.72,name='lip'))
    for sg,c in o['cords'].items(): f=tris(c['V'],c['Q']); out.append(dict(V=c['V'],F=f,N=normals(c['V'],f),color=np.where(c['tip'][:,None],[.55,.55,.57],CO['cord']),name='cord'))
    return out
def everything(R=None,P=None,wear=('hoodie','shorts'),hair=True):
    import prev; from hairD import scalp,coloured,build_hair
    if R is None: R,P=drawing_pose()
    import paint; from mesh2 import cc
    G=pickle.load(open('skin3.pkl','rb')); W=pickle.load(open('rig2.pkl','rb'))['W']; cw=pickle.load(open('clothw.pkl','rb')); o=[]
    M2,Q2=cc(len(G['X']),G['Q']); X2=M2@G['X']; W2=np.asarray(M2@W); W2/=W2.sum(1,keepdims=True); hd=np.asarray(M2@G['hd'].astype(float))>.999; F=tris(X2,Q2); V=skin(X2,W2,R,P,0); N=normals(V,F); C=paint.skin(X2)/255; C=C+(paint.HATCH/255-C)*(.62*paint.hatch(X2))[:,None]; w=st(133.,137.5,X2[:,1]); C=CO['skin']+(C-CO['skin'])*w[:,None]; s_=st(128.5,130,X2[:,1])
    if hair: C=C+(np.array([.21,.165,.155])-C)*(scalp(X2)*hd)[:,None]
    nk=st(129.6,131.4,X2[:,1]-.22*X2[:,0])*st(136.6,135.2,X2[:,1]-.12*np.maximum(X2[:,2],0))*st(7.5,5.5,np.hypot(X2[:,0],X2[:,2]+1)); C=C*(1-nk[:,None]*np.array([.115,.285,.30]))
    fb=~hd[F].all(1); o.append(dict(V=V,F=F[fb],N=N,color=C,name='body')); o.append(dict(V=V,F=F[~fb],N=N,color=C,name='face'))
    if 'hoodie' in wear: o+=hoodie(R,P,cw)
    if 'shorts' in wear: o+=garment('shorts',R,P,cw,CO['shorts'],lambda t:CO['shorts']*.8 if t['V'][:,1].mean()>90 else CO['white'])
    if 'panty' in wear: o+=garment('panty',R,P,cw,CO['white'],lambda t:CO['white']*.96)
    if 'bra' in wear: o+=garment('bra',R,P,cw,CO['white'],lambda t:CO['white']*.96)
    h=prev.ms()[1:]
    if hair: C=pickle.load(open('hair3.pkl','rb')); h+=[dict(m,name='hair') for m in coloured(C)]
    return o+h
def drawing(cx,cy,span,size):
    con,_=concept(); w,h=size; s=h/span; M=np.float32([[1/(s*K),0,CX+(cx-(w/2)/s)/K],[0,1/(s*K),GY-(cy+span/2)/K]]); return cv2.warpAffine(con,M,size,flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderValue=(255,255,255))
if __name__=='__main__':
    o=everything(); size=(800,1500); span=170.; c=drawing(0,80,span,size); a=rast.render(o,0,0,center=(0,80,0),span=span,size=size,mode='clay',bg=(1,1,1)); a=a if a.shape==c.shape else cv2.resize(a,size); cv2.imwrite(S+'all0.png',np.hstack([c,a[...,::-1] if False else a,(c*.5+a*.5).astype(np.uint8)])); print(a.shape)
