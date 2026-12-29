"""stage 2: arms down with the base's own joint weights (they carry the shoulder cap it was modelled for), a carrying angle at the elbow, then bust; head, hands and feet from the finished skin"""
from fig1 import *; from cover import dressed,look,plain,sheet; import sys
O='../out/fg/'
def fold(W,bn,side='L'):
    """weights of the main bones; helper bones go to the bone they hang on"""
    g=lambda *k:W[:,[i for i,n in enumerate(bn) if any(q in n for q in k)]].sum(1); s='_%s_'%side
    hand=g(*['J_Bip'+s+k for k in ('Hand','Thumb','Index','Middle','Ring','Little')]); low=g('J_Bip'+s+'LowerArm','J_Sec'+s+'LowerSleeve','J_Sec'+s+'TipSleeve'); up=g('J_Bip'+s+'UpperArm'); cl=g('J_Bip'+s+'Shoulder'); return cl,up,low,hand
def rot(a,b):
    """shortest turn from direction a to b"""
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); v=np.cross(a,b); c=a@b; K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
def aa(ax,t): ax=np.asarray(ax,float)/np.linalg.norm(ax); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def dq(P,Ws,Rs,ts):
    """dual quaternion skinning (keeps the volume of a turning joint)"""
    from scipy.spatial.transform import Rotation as Ro
    q=np.array([Ro.from_matrix(R).as_quat()[[3,0,1,2]] for R in Rs]); q=np.where((q@q[0])[:,None]<0,-q,q); mul=lambda a,b:np.stack([a[...,0]*b[...,0]-(a[...,1:]*b[...,1:]).sum(-1),*(a[...,0:1]*b[...,1:]+b[...,0:1]*a[...,1:]+np.cross(a[...,1:],b[...,1:])).T],-1); d=.5*np.array([mul(np.r_[0,t],r) for t,r in zip(ts,q)]); r=Ws@q; e=Ws@d; l=np.linalg.norm(r,axis=1,keepdims=True); r/=l; e/=l; e-=r*(r*e).sum(1,keepdims=True); R=Ro.from_quat(r[:,[1,2,3,0]]).as_matrix(); con=r*[1,-1,-1,-1]; t=2*mul(e,con)[:,1:]; return np.einsum('nij,nj->ni',R,P)+t
VAL,FLEX,CLD=9.,5.,8.
def lowered(D,Sx,old,J0,mix=.5):
    """arm joints: shoulder Sx (after the collar bone has dropped by CLD degrees), wrist where the finished skin has it"""
    X,Q,L,m,wa,W=D['T'],D['Q'],D['L'],D['m'],D['wa'],D['W']; s=np.where(X[:,0]>=0,1,-1.); P=X.copy(); bn=pickle.load(open('fig1_bn.pkl','rb')); cl,up,low,hand=fold(W,bn); tot=cl+up+low+hand; rest=1-tot
    f=lambda p:np.array([SH[0]+(p[0]-SH0[0])*AL,SH[1]+(np.interp(p[0]-SH0[0],*AY)-125.9)+(p[1]-np.interp(p[0]-SH0[0],*AY)),SH[2]+.4+np.interp(p[0]-SH0[0],*AZ)+(p[2]-np.interp(p[0]-SH0[0],*AZ))]); E0,H0=f(J0['J_Bip_L_LowerArm']),f(J0['J_Bip_L_Hand']); S0=SH.copy(); C0=np.array([2.0,127.6,.3])
    q=(wa>.9)&(X[:,0]>H0[0]-1.2)&(X[:,0]<H0[0]+1.2); off=X[q].mean(0)-H0; Wt=old[q].mean(0)-off*0; R1=rotz(-np.radians(CLD)); S1=C0+R1@(S0-C0); S1=S1+(np.asarray(Sx)-S1); l1,l2=np.linalg.norm(E0-S0),np.linalg.norm(H0-E0); u=Wt-S1; Lc=np.linalg.norm(u); u/=Lc; k=(l1+l2)
    n=np.array([u[1],-u[0],0]); n/=np.linalg.norm(n); n*=-np.sign(n[0]) if n[0]>0 else 1; a=np.radians(VAL); b=np.radians(FLEX); h=l1*l2/Lc; E1=S1+u*(Lc*l1/k)+n*h*np.sin(a)+np.array([0,0,-1.])*h*np.sin(b); print('joints: shoulder',S1.round(2),'elbow',E1.round(2),'wrist',Wt.round(2),'arm length',(l1+l2).round(2),'span',Lc.round(2))
    R2=rot(E0-S0,E1-S1); R3=rot(R2@(H0-E0),Wt-E1)@R2; sc1=np.linalg.norm(E1-S1)/l1; sc2=np.linalg.norm(Wt-E1)/l2
    # small length differences are taken up along the bones first
    ax=X[:,0]; t1=np.clip((ax-S0[0])/(E0[0]-S0[0]),0,1); t2=np.clip((ax-E0[0])/(H0[0]-E0[0]),0,1); P[:,0]=np.where((ax>0)&(wa>.01),ax+(t1*(sc1-1)*l1+t2*(sc2-1)*l2)*st(.0,.5,wa),ax); E0s=E0+[(sc1-1)*l1,0,0]; H0s=H0+[(sc1-1)*l1+(sc2-1)*l2,0,0]; R2=rot(E0s-S0,E1-S1); R3=rot(R2@(H0s-E0s),Wt-E1)@R2
    Ws=np.stack([rest,cl,up,low+hand],1); Rs=[np.eye(3),R1,R2,R3]; ts=[np.zeros(3),S1-R1@S0,S1-R2@S0,E1-R3@E0s]; r=X[:,0]>-1e-9; Y=P.copy(); lb=sum(Ws[:,[i]]*(P@Rs[i].T+ts[i]) for i in range(4)); dqs=dq(P,Ws,Rs,ts); Y[r]=(lb*(1-mix)+dqs*mix)[r]; Y[~r]=(Y*[-1,1,1])[m][~r]; return Y,dict(S=S1,E=E1,W=Wt,C=C0)
def joined(Y,old,D,J):
    """hands, feet and head are those of the finished skin; the change is spread over wrist, ankle and neck"""
    x,y,z=old.T; ax=abs(x); wa=D['wa']; a=abs(D['T'][:,0]); xw=SH[0]+43.15*AL; hand=st(xw-7.,xw-.5,a)*(wa>.5); foot=st(16.,9.5,y); head=st(131.2,134.2,y+.10*z)*((ax<9)|(y>137)); w=np.maximum(np.maximum(hand,foot),head); return Y+(old-Y)*w[:,None],w
def show(X,D,name,views=((0,0),(40,0),(90,0),(180,0)),c=(0,80,0),span=166,size=(560,1000),cols=4):
    k=dressed(X,D['Q'],D['L'],D['wa']); sheet([look(k,a,e,center=c,span=span,size=size) for a,e in views],cols,O+name+'.png')
UP=((0,0),(35,0),(90,0),(180,0),(20,-25),(0,35))
if __name__=='__main__':
    D=pickle.load(open('fig1.pkl','rb')); old=pickle.load(open(OLD,'rb'))['X']; J0=base()['J']; Y,J=lowered(D,(11.0,125.3,-1.3),old,J0); Y,w=joined(Y,old,D,J); D.update(A=Y,J3=J,joinw=w); pickle.dump(D,open('fig2.pkl','wb')); show(Y,D,'d1'); show(Y,D,'d2',UP,(0,120,0),46,(720,720),3)
